// Display only. Keep protocol IDs, Python names and YAML values unchanged.
const labels: Record<string, string> = {
  direct: '实时', white: '白色', red: '红色', green: '绿色', blue: '蓝色', cyan: '青色',
  aim: '瞄准键', left: '左键', middle: '中键', right: '右键', forward: '前进键',
  backward: '后退键', wheel_up: '向上滚动', wheel_down: '向下滚动',
  middle_forward: '中线前键', middle_backward: '中线后键', bottom: '底部按键',
  wheel_left: '滚轮左倾', wheel_right: '滚轮右倾', wheel: '滚轮', logo: '标志', strip: '灯带',
  disabled: '禁用', mouse: '鼠标', keyboard: '键盘', macro: '宏', dpi_switch: '切换 DPI',
  profile_switch: '切换配置', system: '系统', consumer: '多媒体', hypershift_toggle: 'Hypershift 键',
  scroll_mode_toggle: '切换滚轮模式', custom: '自定义', power_down: '关机', sleep: '睡眠', wake_up: '唤醒',
  left_control: '左 Ctrl', left_shift: '左 Shift', left_alt: '左 Alt', left_gui: '左 Win',
  right_control: '右 Ctrl', right_shift: '右 Shift', right_alt: '右 Alt', right_gui: '右 Win',
}
export function label(id: string) {
  return labels[id] ?? id
}
