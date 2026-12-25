# RazerQDHID · Windows x64

解压整个目录后运行 RazerQDHID.exe，保留旁边的 _internal。需要 Microsoft Edge WebView2 运行时，无需安装 Python 或 Node。软件仅在运行期间通过本机随机端口提供静态资源，鼠标通信使用原生 HIDAPI。

1. 插入鼠标，点击 Connect to mouse。默认只读。页面编辑可能改变显示，切换标签重新读取即可。只读模式会在设备通信层拦截写入。
2. 需要改动时，返回连接页，勾选允许写入并在系统弹窗中确认。部分控件会自动写入，切换页面或关闭前请等待操作完成。返回连接页会丢失未保存的界面状态。
3. 断开后重新插入，点返回连接页再连接。多只相同型号建议只连接目标鼠标。避免其他配置软件同时操作。
4. Info 的原始命令、重置、Python 控制台及自定义 VID/PID 是高级功能。不要执行来源不明的脚本。控制台在 Pyodide 内运行，未提供本机 Python 执行入口。
5. 仅实测有线 Basilisk V3 1532:0099 只读操作。V3 Pro 沿用已有协议，未实测。

## 源码构建

准备 Node 22、npm ci、项目工作流所列 public/pyodide 0.26.2，以及 Python 3.12 x64 虚拟环境。在仓库根目录执行以下命令。目标目录下不能已有 RazerQDHID 文件夹。

    uv pip install -r desktop/requirements.txt
    python desktop/build.py dist-ssr

普通 npm run build 继续生成 WebHID 网页版。桌面版使用 Vite desktop 模式。EXE 加 --self-test 可在隐藏窗口中进行只读实机检查，返回码 0 表示通过。
