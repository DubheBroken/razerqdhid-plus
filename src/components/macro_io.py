# Runs inside Pyodide, sharing the protocol and connected device.
def macro_action(action, mid, rows):
    def decode(raw):
        result = []
        for op in pt.MacroOp.list_from_bytes(raw):
            kind = op.get_category()
            if len(op.op_value) != op.MACRO_OP_VALUE_SIZE[op.op_type]:
                raise ValueError('宏数据不完整')
            if kind == 'keyboard':
                args = op.get_keyboard()
            elif kind == 'mouse_button':
                args = {'mask': op.get_mouse_button().value}
            elif kind == 'delay':
                args = {'value': op.get_delay()}
            elif kind == 'mouse_wheel':
                args = {'value': op.get_mouse_wheel()}
            else:
                args = {'raw': bytes(op).hex()}
            result.append(dict(kind=kind, **args))
        return result

    def encode(row):
        kind = row['kind']
        op = pt.MacroOp()
        if kind == 'keyboard':
            op.set_keyboard(row['key'], is_up=row['is_up'])
        elif kind == 'mouse_button':
            op.set_mouse_button(pt.MacroOpMouseButton(row['mask']))
        elif kind == 'mouse_wheel':
            op.set_mouse_wheel(row['value'])
        elif kind == 'delay':
            op.set_delay(row['value'])
        elif kind in ('system', 'consumer'):
            data = bytes.fromhex(row['raw'])
            if len(decode(data)) != 1 or decode(data)[0]['kind'] != kind:
                raise ValueError('原始动作不匹配')
            if kind == 'consumer':
                parsed = pt.MacroOp.list_from_bytes(data)[0]
                op.set_consumer(**parsed.get_consumer())
                return bytes(op)
            return data
        else:
            raise ValueError('未知动作')
        return bytes(op)

    if action == 'read':
        return decode(device.get_macro_function(mid))
    def default_binding(button):
        bf = pt.ButtonFunction()
        if button == pt.Button.MIDDLE_BACKWARD:
            return bf.set_dpi_switch(pt.FnDpiSwitch.NEXT_LOOP)
        if button == pt.Button.MIDDLE_FORWARD:
            return bf.set_scroll_mode_toggle()
        if button == pt.Button.BOTTOM:
            return bf.set_profile_switch(pt.FnProfileSwitch.NEXT_LOOP)
        if button == pt.Button.AIM:
            return bf.set_dpi_switch(pt.FnDpiSwitch.AIM, dpi=(400, 400))
        turbo = 20 if button in (pt.Button.WHEEL_LEFT, pt.Button.WHEEL_RIGHT) else None
        return bf.set_mouse(pt.FnMouse[button.name], turbo=turbo)

    def references():
        found = {}
        for profile in dict.fromkeys([pt.Profile.DIRECT] + device.get_profile_list()):
            for layer in pt.Hypershift:
                for button in pt.Button:
                    bf = device.get_button_function(button, layer, profile=profile)
                    if bf._fn_class in (3, 4, 5, 15) and bf.get_macro()['macro_id'] == mid:
                        found[profile, layer, button] = bf
        return found

    def apply(address, bf):
        profile, layer, button = address
        device.set_button_function(bf, button, layer, profile=profile)
        actual = device.get_button_function(button, layer, profile=profile)
        if (actual._fn_class, actual.get_fn_value()) != (bf._fn_class, bf.get_fn_value()):
            raise RuntimeError('恢复按键回读失败：' + button.name)

    if action in ('bindings', 'delete'):
        if mid not in device.get_macro_list():
            raise RuntimeError('宏已不存在，请刷新')
        found = references()
        plan = [[p.name.lower(), h.value, b.name.lower(), bytes(bf).hex()]
                for (p,h,b),bf in found.items()]
        if action == 'bindings':
            return plan
        if rows != plan:
            raise RuntimeError('绑定已变化，请重新确认')
        changed = []
        try:
            for address in found:
                changed.append(address)
                apply(address, default_binding(address[2]))
            if found and references():
                raise RuntimeError('仍有按键绑定该宏，未删除')
            device.delete_macro(mid)
            if mid in device.get_macro_list():
                raise RuntimeError('删除未生效')
        except Exception as exc:
            if mid not in device.get_macro_list():
                return len(changed)
            failures = []
            for address in reversed(changed):
                try:
                    apply(address, found[address])
                except Exception:
                    failures.append('/'.join(x.name for x in address))
            if failures:
                raise RuntimeError('宏仍保留，以下绑定回滚失败：'+', '.join(failures)) from exc
            raise
        return len(changed)


    data = b''.join(map(encode, rows))
    if not data or decode(data) != rows:
        raise ValueError('动作校验失败')
    if action == 'preview':
        return len(data)
    exists = mid in device.get_macro_list()
    if action not in (('overwrite', 'overwrite_without_info') if exists else ('create',)):
        raise RuntimeError('宏列表已变化，请刷新后重试')
    old = device.get_macro_function(mid) if exists else None
    if old == data:
        return 'unchanged'
    info = None
    if exists:
        try:
            info = device.get_macro_info(mid)
        except pt.RazerException as exc:
            # A macro created without Synapse metadata may reject the first
            # description read. Never suppress a timeout or a later chunk error.
            rr = exc.args[1] if len(exc.args) > 1 else None
            if not (isinstance(rr, pt.Report) and rr.status == pt.Status.FAIL
                    and rr.command_class == 6 and rr.command_id.id == 0x8c
                    and bytes(rr.arguments[:6]) == mid.to_bytes(2, 'big') + bytes(4)):
                raise
            if action != 'overwrite_without_info':
                return 'no_info'
            if device.get_macro_function(mid) != old:
                raise RuntimeError('宏内容已变化，停止覆盖')


    def write(payload):
        device.set_macro_function(mid, payload)
        if info:
            device.set_macro_info(mid, info)
        if device.get_macro_function(mid) != payload:
            raise RuntimeError('写入后的宏与草稿不一致')

    if exists:
        device.delete_macro(mid)
    try:
        write(data)
    except Exception:
        if exists:
            try:
                if mid in device.get_macro_list():
                    device.delete_macro(mid)
                write(old)
            except Exception:
                raise RuntimeError('写入和恢复均失败，请检查板载宏')
            raise RuntimeError('写入失败，已恢复原宏动作')
        raise

macro_action(action, mid, rows)
