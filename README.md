# RazerQDHID Plus

## 项目简介

RazerQDHID Plus 是基于 [RazerQDHID](https://github.com/geezmolycos/razerqdhid) 二次开发的下游分支，提供 Windows WebView 客户端、网页界面和 Python 脚本。支持雷蛇 Basilisk V3 系列鼠标 DPI调节、按键映射、灯光策略编辑、板载宏查看和编辑。重点优化了GUI交互方式，使其更简单好用。

## 三种启动方式

| 方式 | 启动方法 | 环境要求 | 适用场景 |
| --- | --- | --- | --- |
| **WebView 客户端（推荐）** | 解压发布包完整目录，运行 [RazerQDHID.exe](./desktop/README.md) | Windows x64、Edge WebView2 运行时 | 日常图形化配置。首次连接默认只读，使用原生 HIDAPI，不受浏览器 WebHID 限制 |
| WebUI 网页版 | 打开已部署的 HTTPS 页面，或在准备好依赖后运行 `npm run dev`，访问终端显示的 localhost 地址 | 支持 WebHID 的桌面浏览器，Windows 上要求 Chromium 内核低于 153 | 在兼容浏览器中直接调整设置，无需安装客户端 |
| CLI 命令行 | 在仓库根目录运行 `python public/py/test.py` 枚举设备并查看输入报告 | Python、HIDAPI 和 Python 绑定 | 调试设备，或调用 [Python 协议模块](./public/py/) 编写自动化配置脚本 |

### WebUI 浏览器兼容性

**Windows 上，Chromium 内核 153 及以上版本无法通过 WebUI 配置受影响的雷蛇鼠标。** 即使页面能打开、设备能在选择框中出现，授权后也可能连接失败。Chrome 和 Edge 用户可分别打开 `chrome://version` 和 `edge://version` 查看版本。

此前，Chromium 在 Windows 上构造 HID 设备信息时，将顶层集合的类型默认为物理集合（Physical），导致部分受保护接口未被识别。从 153 版起，浏览器将其正确标记为应用集合（Application），并执行 WebHID 的保护规则。受影响鼠标的配置通道位于受保护的集合中，网页因此无法收发读写配置所需的特性报告（Feature Report）。

建议保留浏览器安全更新，改用 **WebView 客户端** 或 CLI。客户端只用 WebView2 显示界面，由本地 Python 通过 HIDAPI 与鼠标通信。

相关资料：  
[Chromium 官方问题记录 #536063911](https://issues.chromium.org/issues/536063911)   
 [OpenMouse 对雷蛇鼠标在 Chrome 153 上连接失败的排查与版本对比](https://openmouse.app/blog/razer-windows-chrome-153)

## 界面截图

### 基础设置与 DPI 档位

![基础设置中的回报率和 DPI 档位](./basic-settings.png)

### 按键分配

![按键映射与 Hypershift 设置](./button-mapping.png)

### 灯光控制
![灯光控制设置](./light_editor.png)

### 宏编辑器

![编辑宏中的按键动作与延时](./macro-editor.png)

## 编译与部署 / Build and deploy

### 准备依赖 / Prerequisites

安装 Node.js 22（含 npm），在仓库根目录运行 `npm ci`。网页版和桌面版都需要 Pyodide 0.26.2。首次构建时按系统选择下面一组命令，解压后确认 `public/pyodide/pyodide.asm.wasm` 存在。

Use Node.js 22 and run `npm ci` from the repository root. Both builds require Pyodide 0.26.2. Run one of the following once and check that `public/pyodide/pyodide.asm.wasm` exists.

**Windows PowerShell**

```powershell
New-Item -ItemType Directory -Force public/pyodide | Out-Null
$archive = New-TemporaryFile
curl.exe -fL https://github.com/pyodide/pyodide/releases/download/0.26.2/pyodide-core-0.26.2.tar.bz2 -o $archive.FullName
if ($LASTEXITCODE -eq 0) { tar.exe -xjf $archive.FullName -C public/pyodide --strip-components=1 }
Remove-Item -LiteralPath $archive.FullName
```

**Linux / macOS**

```sh
mkdir -p public/pyodide
curl -fsSL https://github.com/pyodide/pyodide/releases/download/0.26.2/pyodide-core-0.26.2.tar.bz2 | tar -xjf - -C public/pyodide --strip-components=1
```

### 网页版 / Web

| 用途 / Task | 命令 / Command |
| --- | --- |
| 本地开发 / Development | `npm run dev` |
| 编译到 `dist/` / Production build | `npm run build` |
| 预览编译结果 / Preview the build | `npm run preview` |

开发或预览时打开终端显示的 localhost 地址。正式部署时，将 `dist/` 内全部文件（包括 `py/` 和 `pyodide/`）上传至静态服务器的 `/razerqdhid/` 路径，通过 HTTPS 访问。若部署到域名根目录，改用 `npm run build -- --base=/`。使用支持 WebHID 的浏览器打开页面，点击「连接鼠标」并选择设备，确认能读取鼠标信息。

For development or preview, open the localhost URL printed by Vite. Serve the entire contents of `dist/` over HTTPS at `/razerqdhid/`, including `py/` and `pyodide/`. For the site root, build with `npm run build -- --base=/`. In a WebHID browser, connect the mouse and verify that its details appear.

**GitHub Pages**

在仓库 Settings → Pages 中将 Source 设为 GitHub Actions。默认路径适用于名为 `razerqdhid` 的项目站点。若仓库改名，请同步修改 [Vite 配置](./vite.config.ts) 中的 `base`。[工作流](./.github/workflows/build.yml) 会自动下载 Pyodide、编译并部署。仅修改 `README.md` 或 `docs/**` 的推送不会触发部署。

Select GitHub Actions under Settings → Pages. If your project site uses a different repository name, update `base` in the Vite config. The workflow downloads Pyodide, builds and deploys the site. Pushes that only change `README.md` or `docs/**` are ignored.

### Windows 桌面版 / Windows desktop (x64)

完成依赖准备后，在 Windows 上安装 uv，运行以下 PowerShell 命令。打包脚本会自行编译前端。若 `dist-ssr/RazerQDHID` 已存在，请将最后一条命令中的 `dist-ssr` 换成新的输出目录。

After preparing the dependencies, install uv on Windows and run these commands in PowerShell. The script builds the frontend automatically. Choose another output directory if `dist-ssr/RazerQDHID` already exists.

```powershell
uv venv --python 3.12 .venv-desktop
uv pip install --python .venv-desktop/Scripts/python.exe -r desktop/requirements.txt
.\.venv-desktop\Scripts\python.exe desktop/build.py dist-ssr
```

分发整个 `dist-ssr/RazerQDHID/` 文件夹，保留 `_internal/`。目标电脑需要 Microsoft Edge WebView2 运行时，双击 `RazerQDHID.exe` 启动。首次连接默认只读，详见[桌面版说明](./desktop/README.md)。

Distribute the entire `dist-ssr/RazerQDHID/` folder, including `_internal/`. The target PC needs Microsoft Edge WebView2 Runtime. Launch `RazerQDHID.exe`. The first connection defaults to read-only mode.

## 上游项目原始介绍 / Original upstream overview

> 以下保留上游作者对原版的说明。当前分支的启动方式和浏览器限制见上文。

更改 Razer Basilisk V3 (雷蛇巴蛇V3) 鼠标配置，使用抓包分析到的协议，没有借助雷蛇任何软件的代码。使用 Python 调用 [libusb/hidapi](https://github.com/libusb/hidapi) 通信，可跨平台使用。实现比较简单，主要是可以更改按键功能，可以读取和修改宏（巨集），其他开源软件没有实现。

借鉴了 [CalcProgrammer1/OpenRGB](https://gitlab.com/CalcProgrammer1/OpenRGB) 和 [openrazer](https://github.com/openrazer/openrazer) 的函数名、命令数值等，但是完全没有使用那些代码。

本项目按照实现的顺序，分为两个部分，一个是实现雷蛇鼠标 HID 协议的 python 脚本部分，另一个是使用 Vue.js 编写的网页应用部分。

这个项目可以通过两种方法使用：

- 其一是在电脑本地运行 python 脚本，这种方式可以使用 python 代码操控鼠标的各项设置，适合编写自动化脚本、绑定快捷键修改鼠标设置等。
- 其二是编译并运行（或直接通过项目发布的网站链接使用） Vue.js 实现的网页应用。这种方式使用时，程序完全在浏览器中运行，没有后端部分，通过浏览器的 WebHID API，前端 JavaScript 代码可以直接和鼠标通信。适合手动调整设置。

因为我只有Razer Basilisk V3 (雷蛇巴蛇V3，有线版) 这一款鼠标，其他的比较贵我没有买，所以目前只支持这一款。诸如无线版，什么终级版、专业版、35K 现在都**不**支持，但是我相信它们的协议都是差不多的，稍微修改一下，有可能可以正常运行，但是我不对可用性做保证，弄坏了也没法负责。

[AlexDaichendt](https://github.com/AlexDaichendt) 指出 V3 Pro 使用的协议和 V3 是一样的，现在已经一并在网页应用中实现了。我发现这两个型号还是有些小区别的，如果有什么问题的话，欢迎提出贡献。

Changes configuration of Razer Basilisk V3 with analyzed reverse-engineered protocol. The project doesn't use proprietary code in Razer Synapse software. It uses python with [libusb/hidapi](https://github.com/libusb/hidapi) to communicate with the mouse, so it's cross-platform.

The implementation is easy, and its main functionality is to be able to bind mouse buttons with on board memory, and can read and alter macros, which other softwares haven't implemented.

The project borrows some definitions and command values from [CalcProgrammer1/OpenRGB](https://gitlab.com/CalcProgrammer1/OpenRGB) and [openrazer](https://github.com/openrazer/openrazer), but other than that, it doesn't use any code from those projects.

In the order of implementation, this project is divided into two parts: first is the python scripts to implement the HID protocol of Razer mouse, and another is the web app written with Vue.js.

This project can be used in two ways:

- The first way is to run the python scripts locally on your computer. In this way python code can be written to control settings of the mouse. It is suitable to use in automation scripting, or changing mouse settings with a hotkey.
- The second way is to compile and run (or access the published website link) the Vue.js web app. With this way, the program runs totally in the browser. There is no backend part. By utilizing WebHID API of the browser, the front-end JavaScript code can communicate directly with the mouse. It is suitable to adjust settings manually.

Because I only have one Basilisk V3 (Wired) mouse, and other models are somewhat expensive, this project only supports this specific model now. For models such as "Ultimate" "Pro" "35K", it is currently NOT supported. However I believe the protocols are mostly the same. With little modification it may be possible to work just fine. Nevertheless I cannot ensure it is usable, and I can't be responsible if it breaks your mouse.

[AlexDaichendt](https://github.com/AlexDaichendt) stated that according to his experience, the V3 Pro model supports the same protocol and it's intergrated into the webapp now. I noticed there are some subtle differences on RGB lighting and sensor between V3 and V3 Pro. Contributions are welcome if you find problems.

## 编译和运行 / Compiling and Running

### 本地运行 python 脚本 / Run python scripts locally

首先，`git clone` 本仓库，然后，查看位于 [public/py 目录](./public/py/)的 python 脚本

下载 [libusb/hidapi](https://github.com/libusb/hidapi)，放到 Python 可以加载的位置。使用 pip 安装 <https://pypi.org/project/hid/>。

Firstly, `git clone` this repository. And then, find python scripts in [public/py folder](./public/py/).

Download [libusb/hidapi](https://github.com/libusb/hidapi) and put it in a place Python can load. Then install <https://pypi.org/project/hid/> with pip.

### 网页应用 / Web app

直接访问 GitHub 简介下方的网址即可使用，需要[浏览器支持 WebHID API](https://developer.mozilla.org/en-US/docs/Web/API/WebHID_API#browser_compatibility)。

网页应用的代码包括 `src` 目录下 Vue.js 编写的网页前端，它通过 [Pyodide](https://github.com/pyodide/pyodide) 在浏览器中运行 [public/py 目录](./public/py/)下的 python 脚本，并使用 WebHID API 实现与 hidapi 相同的接口，以达到免去后端运行的目的。因此，两种运行方式共享一套 python 编写的协议实现。

The web app includes codes in `src` folder written with Vue.js. It runs python scripts located in [public/py folder](./public/py/) in the browser through [Pyodide](https://github.com/pyodide/pyodide). The same interface of hidapi library is reimplemented with WebHID API to eliminate the need of a backend server. Therefore, two ways of running share a same implementation of the protocol with Python.

## 协议逆向文档 / Reverse-engineer documentation

分析出的协议和命令列表见[协议逆向文档](./docs/basic.md)

The protocol and command list analyzed is [this documentation](./docs/basic-en.md).

My native language is Chinese so it was [originally written in Chinese](./docs/basic.md) and translated to English with [豆包](https://www.doubao.com/). It may contain mistakes and bad formatting, it is advised that you can use a webpage translator and compare that version with this version, or just request me to clarify it directly in the issues section.

### AI 总结 / AI Summary

协议逆向文档都说了个啥么，让 AI 总结一下：

这几篇文章围绕雷蛇Basilisk V3有线版鼠标的USB HID协议展开，详细介绍了相关命令及其参数，可用于对鼠标的各种功能进行编程修改。具体内容如下：
1. **《basic.md》**
    - **整体介绍**：介绍了对雷蛇Basilisk V3鼠标USB HID协议逆向工程的成果，涵盖与雷云软件通信的协议内容，包括如何获取及修改鼠标滚轮、DPI、回报率等多种设置。
    - **USB HID设备信息**
        - 鼠标的VID为0x1532，PID为0x0099，固件版本1.2.0，介绍了其4个接口的功能及输入输出报告格式。
        - 鼠标主动发送信息的input report在驱动模式下的相关情况，以及不同endpoint下的具体行为。
        - Feature report报文格式及相关结构体定义，说明电脑与鼠标间的命令发送接收方式及该鼠标的transaction_id。
    - **Flash存储器管理机制**：介绍鼠标的Flash存储器（360×256字节）的用途、读写擦除方式以及存储管理流程（available -写入-> used -擦除-> recycled -格式化-> available）。
2. **《cmd_basic.md》**
    - **基本命令列表**：介绍基本命令，包括基本信息获取、滚轮、回报率和DPI几个部分。每个命令用一个2字节数字表示，详细说明了每个命令的读/写命令字节、读取参数长度和数据参数长度，并给出相关示例。
    - **基本系统信息命令**
        - 如`get_serial`获取鼠标序列号，`get_firmware_version`获取固件版本，`get_device_mode`读取或设置鼠标状态等。
        - 还介绍了获取flash存储使用情况、判断鼠标是否准备好以及重置flash等命令。
    - **滚轮相关命令**：包括`get_scroll_mode`（读取或设置滚轮模式）、`get_scroll_acceleration`（读取或设置滚轮加速度）和`get_scroll_smart_reel`（读取或设置智能切换滚轮模式）。
    - **性能相关命令**：涵盖`get_polling_rate`（获取回报率）、`get_dpi_xy`（获取当前DPI）和`get_dpi_stages`（读取或设置可切换的DPI等级列表）。
3. **《cmd_button.md》**
    - **按键设置命令**：主要介绍`get_button_function`命令，用于读取或设置按键功能。
    - **命令参数说明**
        - 读取参数包括profile编号、鼠标按键编号和是否为hypershift下的功能。
        - 数据参数代表按下硬件按钮后触发的软件功能，详细介绍了功能类别（如禁用、鼠标类、键盘类、宏等）及其对应的数据格式。
    - **功能类别解释**：对每个功能类别（如鼠标双击、鼠标连击、键盘连击、系统电源控制等）的功能数据编码含义进行详细解释，并给出相关示例。
4. **《cmd_led.md》**
    - **LED命令介绍**：鼠标LED分为滚轮、LOGO和灯条三个区域，介绍了相关命令用于设置灯效和亮度。
    - **具体命令**
        - `get_led_effect`设置某个profile某个区域的灯效，介绍了不同灯效模式（熄灭、静态颜色、RGB循环、RGB波浪等）的数据参数格式。
        - `set_led_static`需配合`get_led_effect`的特定模式使用，可立即设置所有区域每颗灯的颜色。
        - `get_led_brightness`用于设置（读取）某个区域LED的亮度。
5. **《cmd_macro.md》**
    - **宏命令介绍**：介绍鼠标在Flash存储器中存储宏的相关命令，宏与profile独立，全局存储，有2字节ID及描述和内容。
    - **具体命令**
        - 如`get_macro_count`获取宏总数，`get_macro_list`获取宏ID，`get_macro_info`获取指定宏的描述等。
        - 还有删除宏、获取或设置宏大小以及设置或读取宏内容的命令，并介绍了宏内容数据的编码方式（包括键盘、鼠标、延时等操作的编码）。
6. **《cmd_profile.md》**
    - **Profile命令介绍**：巴蛇V3鼠标板载内存可存5个profile（编号1 - 5）及一个特殊的direct profile（编号0），介绍了相关操作命令。
    - **具体命令**
        - 如`get_profile_total_count`读取profile总数，`get_profile_available_count`读取当前启用的profile数量，`get_profile_list`读取当前启用的profile列表。
        - 还有新建、删除profile以及读取或写入profile描述信息的命令。
7. **《cmd_sensor.md》**
    - **传感器命令介绍**：介绍控制鼠标光学传感器抬升距离、校准设置等相关命令，包括雷蛇软件中的几种校准设置方式。
    - **具体命令**
        - 如`get_sensor_state`判断是否使用校准设置，`set_sensor_calibration`使鼠标进入或退出自行校准模式等。
        - 还介绍了设置鼠标使用固定抬升距离还是校准信息的`get_sensor_lift`命令，以及获取和写入校准结果及计算值的相关命令，并对校准算法及相关参数进行了说明。

What in tarnation does the author written in the documentations? Let AI summarize:

These articles focus on the USB HID protocol of the Razer Basilisk V3 wired mouse and introduce relevant commands and their parameters in detail, which can be used for programming to modify various functions of the mouse. The specific content is as follows:
1. **《basic.md》**
    - **Overall Introduction**: It introduces the results of the reverse engineering of the USB HID protocol of the Razer Basilisk V3 mouse, covering the protocol content for communication with the Razer Synapse software, including how to obtain and modify various settings such as the mouse wheel, DPI, polling rate, etc.
    - **USB HID Device Information**
        - The mouse has a VID of 0x1532, a PID of 0x0099, and a firmware version of 1.2.0. It also introduces the functions of its 4 interfaces and the input/output report formats.
        - The input report of information actively sent by the mouse in the driver mode and the specific behaviors at different endpoints.
        - The Feature report message format and the related structure definition, explaining the command sending and receiving methods between the computer and the mouse and the transaction_id of this mouse.
    - **Flash Memory Management Mechanism**: It introduces the use, read/write/erase methods, and storage management process (available - write -> used - erase -> recycled - format -> available) of the mouse's Flash memory (360 × 256 bytes).
2. **《cmd_basic.md》**
    - **Basic Command List**: It introduces basic commands, including several parts such as basic information acquisition, scroll wheel, polling rate, and DPI. Each command is represented by a 2 - byte number, and it details the read/write command bytes, read parameter length, and data parameter length for each command, along with relevant examples.
    - **Basic System Information Commands**
        - Such as `get_serial` to obtain the mouse serial number, `get_firmware_version` to obtain the firmware version, `get_device_mode` to read or set the mouse state, etc.
        - It also introduces commands to obtain the flash storage usage, determine whether the mouse is ready, and reset the flash.
    - **Scroll Wheel - related Commands**: Including `get_scroll_mode` (to read or set the scroll wheel mode), `get_scroll_acceleration` (to read or set the scroll wheel acceleration), and `get_scroll_smart_reel` (to read or set the intelligent scroll wheel mode switching).
    - **Performance - related Commands**: Covering `get_polling_rate` (to obtain the polling rate), `get_dpi_xy` (to obtain the current DPI), and `get_dpi_stages` (to read or set the list of switchable DPI levels).
3. **《cmd_button.md》**
    - **Button Setting Commands**: It mainly introduces the `get_button_function` command, which is used to read or set the button function.
    - **Command Parameter Explanation**
        - The read parameters include the profile number, the mouse button number, and whether it is a function under hypershift.
        - The data parameter represents the software function triggered after pressing the hardware button. It details the function categories (such as disable, mouse category, keyboard category, macro, etc.) and their corresponding data formats.
    - **Function Category Explanation**: It explains in detail the encoding meaning of the function data for each function category (such as double - click of mouse, multiple clicks of mouse, multiple clicks of keyboard, system power control, etc.) and gives relevant examples.
4. **《cmd_led.md》**
    - **LED Command Introduction**: The mouse LED is divided into three areas: the scroll wheel, the LOGO, and the light strip. It introduces relevant commands for setting the light effect and brightness.
    - **Specific Commands**
        - `get_led_effect` is used to set the light effect of a certain area in a certain profile. It introduces the data parameter formats for different light effect modes (off, static color, RGB cycle, RGB wave, etc.).
        - `set_led_static` needs to be used in combination with a specific mode of `get_led_effect` and can immediately set the color of each light in all areas.
        - `get_led_brightness` is used to set (read) the brightness of the LED in a certain area.
5. **《cmd_macro.md》**
    - **Macro Command Introduction**: It introduces the commands related to storing macros in the Flash memory of the mouse. The macros are independent of profiles and are stored globally, with a 2 - byte ID and a description and content.
    - **Specific Commands**
        - Such as `get_macro_count` to obtain the total number of macros, `get_macro_list` to obtain the macro IDs, `get_macro_info` to obtain the description of a specified macro, etc.
        - There are also commands to delete macros, obtain or set the size of macros, and set or read the content of macros. It also introduces the encoding method of the macro content data (including the encoding of operations such as keyboard, mouse, delay, etc.).
6. **《cmd_profile.md》**
    - **Profile Command Introduction**: The on - board memory of the Viper V3 mouse can store 5 profiles (numbered 1 - 5) and a special direct profile (numbered 0). It introduces the relevant operation commands.
    - **Specific Commands**
        - Such as `get_profile_total_count` to read the total number of profiles, `get_profile_available_count` to read the number of currently enabled profiles, `get_profile_list` to read the list of currently enabled profiles.
        - There are also commands to create, delete profiles, and read or write the description information of profiles.
7. **《cmd_sensor.md》**
    - **Sensor Command Introduction**: It introduces the commands related to controlling the lift - off distance of the mouse optical sensor, calibration settings, etc., including several calibration setting methods in the Razer software.
    - **Specific Commands**
        - Such as `get_sensor_state` to determine whether to use calibration settings, `set_sensor_calibration` to make the mouse enter or exit the self - calibration mode, etc.
        - It also introduces the `get_sensor_lift` command to set whether the mouse uses a fixed lift - off distance or calibration information, as well as commands related to obtaining and writing calibration results and calculation values, and explains the calibration algorithm and related parameters.
