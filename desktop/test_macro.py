"""Offline macro codec and failure tests. No HID calls."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'public/py'))
import qdrazer.protocol as pt

source = (ROOT / 'src/components/macro_io.py').read_text('utf8')
exec(source.split('\nmacro_action(action, mid, rows)')[0])
steps = [dict(kind='mouse_button', mask=3), dict(kind='delay', value=256),
         dict(kind='mouse_button', mask=0), dict(kind='keyboard', key=4, is_up=False),
         dict(kind='mouse_wheel', value=-2), dict(kind='keyboard', key=4, is_up=True)]


class Mock:
    def __init__(self):
        self.data = {}
        self.fail = False
        self.bindings = {}
        self.writes = []

    def get_profile_list(self):
        return [pt.Profile.WHITE,pt.Profile.RED]

    def get_button_function(self, button, hs, *, profile):
        return self.bindings.get((profile,hs,button),pt.ButtonFunction())

    def set_button_function(self, bf, button, hs, *, profile):
        addr = profile,hs,button
        self.writes.append(addr)
        self.bindings[addr]=bf
        if self.fail:
            self.fail=False
            raise IOError()

    def get_macro_list(self):
        return list(self.data)

    def delete_macro(self, i):
        del self.data[i]

    def get_macro_info(self, i):
        return b'info'

    def set_macro_info(self, i, data):
        assert data == b'info'

    def get_macro_function(self, i):
        return self.data[i]

    def set_macro_function(self, i, data):
        self.data[i] = data
        if self.fail:
            self.fail = False
            raise IOError()


class Tests(unittest.TestCase):
    def setUp(self):
        global device
        device = Mock()

    def test_macro_modes(self):
        for mode in (pt.FnClass.MACRO_FIXED, pt.FnClass.MACRO_TOGGLE,
                     pt.FnClass.MACRO_HOLD, pt.FnClass.MACRO_SEQUENCE):
            binding = pt.ButtonFunction().set_macro(9565, mode=mode, times=3)
            values = binding.get_macro()
            self.assertEqual(values['macro_id'], 9565)
            self.assertEqual(values['mode'], mode)
            self.assertEqual(values.get('times', 1), 3 if mode == pt.FnClass.MACRO_FIXED else 1)
            self.assertEqual(bytes(pt.ButtonFunction().set_macro(**values)), bytes(binding))

    def test_consumer(self):
        for key in (0, 0xe9, 0x236, 0x237, 0x238, 0xffff):
            for is_b in (True, False):
                op = pt.MacroOp()
                op.set_consumer(key=key, is_b=is_b)
                data = bytes([6 if is_b else 5])+key.to_bytes(2,'big')
                self.assertEqual(bytes(op), data)
                self.assertEqual(pt.MacroOp.list_from_bytes(data)[0].get_consumer(),
                                 dict(key=key, is_b=is_b))

    def test_cycle(self):
        self.assertEqual(macro_action('preview', 1, steps), 13)
        self.assertFalse(device.data)
        macro_action('create', 1, steps)
        self.assertEqual(macro_action('read', 1, []), steps)
        macro_action('overwrite', 1, steps[:3])
        self.assertEqual(macro_action('read', 1, []), steps[:3])
        macro_action('delete', 1, [])
        self.assertFalse(device.data)

    def test_restore(self):
        macro_action('create', 1, steps)
        device.fail = True
        with self.assertRaisesRegex(RuntimeError, '已恢复'):
            macro_action('overwrite', 1, steps[:3])
        self.assertEqual(macro_action('read', 1, []), steps)

    def test_missing_description(self):
        macro_action('create', 1, steps)
        rr = pt.Report.new(6, 0x8c, 70)
        rr.status = pt.Status.FAIL
        rr.arguments[1] = 1
        def fail(_):
            raise pt.RazerException('description unavailable', rr)
        device.get_macro_info = fail
        self.assertEqual(macro_action('overwrite', 1, steps[:3]), 'no_info')
        self.assertEqual(macro_action('read', 1, []), steps)
        rr.arguments[3] = 64
        with self.assertRaises(pt.RazerException):
            macro_action('overwrite_without_info', 1, steps[:3])
        self.assertEqual(macro_action('read', 1, []), steps)
        rr.arguments[3] = 0
        macro_action('overwrite_without_info', 1, steps[:3])
        self.assertEqual(macro_action('read', 1, []), steps[:3])

    def test_tilt_and_address(self):
        from qdrazer.device import Device
        from unittest.mock import Mock as M
        dev = Device()
        left = pt.ButtonFunction().set_mouse(pt.FnMouse.WHEEL_LEFT, turbo=20)
        right = pt.ButtonFunction().set_mouse(pt.FnMouse.WHEEL_RIGHT, turbo=20)
        self.assertEqual(bytes(left).hex(),'0e036800140000')
        self.assertEqual(bytes(right).hex(),'0e036900140000')
        stale = (0,14,1,bytes.fromhex('07010400000000'))
        dev.sr_with = M(side_effect=[stale,(0,52,1,bytes(left))])
        self.assertEqual(bytes(dev.get_button_function(pt.Button.WHEEL_LEFT,profile=pt.Profile.DIRECT)),bytes(left))
        dev.sr_with = M(return_value=stale)
        with self.assertRaises(pt.RazerException):
            dev.get_button_function(pt.Button.WHEEL_LEFT,profile=pt.Profile.DIRECT)

    def test_delete_all_buttons(self):
        device.data[7]=b'old'
        untouched=(pt.Profile.WHITE,pt.Hypershift.OFF,pt.Button.LEFT)
        device.bindings[untouched]=pt.ButtonFunction().set_macro(8)
        modes=[pt.FnClass.MACRO_FIXED,pt.FnClass.MACRO_HOLD,pt.FnClass.MACRO_TOGGLE,pt.FnClass.MACRO_SEQUENCE]
        for i,b in enumerate(pt.Button):
            device.bindings[(pt.Profile.DIRECT,pt.Hypershift.ON,b)]=pt.ButtonFunction().set_macro(7,mode=modes[i%4])
        addr=(pt.Profile.RED,pt.Hypershift.OFF,pt.Button.MIDDLE_BACKWARD)
        device.bindings[addr]=pt.ButtonFunction().set_macro(7)
        plan=macro_action('bindings',7,[])
        self.assertFalse(device.writes)
        self.assertEqual(len(plan),14)
        self.assertEqual(macro_action('delete',7,plan),14)
        self.assertNotIn(untouched,device.writes)
        self.assertEqual(device.bindings[untouched].get_macro()['macro_id'],8)
        self.assertEqual(bytes(device.bindings[addr]).hex(),'06010600000000')
        self.assertNotIn(7,device.data)

    def test_delete_changed_and_rollback(self):
        device.data[7]=b'old'
        addr=pt.Profile.WHITE,pt.Hypershift.OFF,pt.Button.WHEEL_LEFT
        device.bindings[addr]=pt.ButtonFunction().set_macro(7)
        with self.assertRaises(RuntimeError):
            macro_action('delete',7,[])
        self.assertFalse(device.writes)
        device.fail=True
        with self.assertRaises(IOError):
            macro_action('delete',7,macro_action('bindings',7,[]))
        self.assertEqual(device.bindings[addr].get_macro()['macro_id'],7)
        self.assertIn(7,device.data)

    def test_conflict(self):
        macro_action('create', 1, steps)
        with self.assertRaises(RuntimeError):
            macro_action('create', 1, steps[:3])
        self.assertEqual(macro_action('read', 1, []), steps)

    def test_opaque(self):
        device.data[1] = bytes([pt.MacroOpClass.CONSUMER_A.value, 1, 3])
        rows = macro_action('read', 1, [])
        self.assertEqual(macro_action('preview', 1, rows), 3)

if __name__ == '__main__':
    unittest.main()
