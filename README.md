# 词库转换工作流 (Lexicon Conversion Workflow)

将 JSON 词库批量转换为 Windows 10 微软拼音 **自学习词汇** `.dat` 格式的完整自动化工具。

## 主要特性

- ✅ 批量处理 JSON 词库文件,递归处理子目录
- ✅ 保持与源目录相同的文件结构
- ✅ 智能构建系统:优先使用预编译 DLL,失败时自动构建
- ✅ 两阶段转换:JSON → 搜狗拼音 TXT → 微软拼音 DAT (win10mspyss 格式)
- ✅ 线程安全的文件清理,自动处理中间文件和临时编号文件
- ✅ 彩色日志和进度显示
- ✅ 详细的错误报告和容错机制
- ✅ **零 pip 包依赖** - 仅使用 Python 标准库,无需 `pip install`

## 环境要求

### 必需依赖

- **Python 3.8+** (仅标准库,无第三方 pip 包依赖)
- **uv** (Python 脚本运行工具,支持 `uv run` 元数据)
- **.NET SDK 8.0+** (用于运行 imewlconverter)
- **imewlconverter** (第三方 C# 词库转换工具,Apache-2.0 许可)

### 支持平台

本工具支持以下操作系统:
- ✅ Windows 10/11 (推荐使用 PowerShell 或 Git Bash)
- ✅ Linux (Ubuntu, Debian, CentOS 等)
- ✅ macOS (Intel 和 Apple Silicon)

**注意**: 文档中的命令行示例以 Linux/macOS 为主,Windows 用户请使用 PowerShell 或参考对应的 Windows 命令。

## 目录结构

```
conversion-workflow-creator/
├── convert_workflow.py              # 主工作流脚本
├── json_to_sogou.py                 # JSON 到搜狗格式转换模块
├── imewlconverter/                  # imewlconverter 源码 (git submodule)
├── imewlconverter_publish/          # 预编译 DLL (可选,加速构建)
├── lexicon/                         # 输入词库目录 (git submodule)
├── temp/                            # 临时文件 (自动创建和清理)
└── output/                          # 输出 .dat 文件 (自动创建)
```

## 快速开始

### 1. 安装依赖

```bash
# 安装 uv (如果未安装)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 安装 .NET SDK 8.0+
# Windows: 从 https://dotnet.microsoft.com/download 下载安装程序
# Linux/macOS: 使用包管理器或官方脚本
```

### 2. 克隆仓库并初始化 Submodule

本项目使用 git submodule 管理依赖。克隆时需要初始化 submodule:

```bash
# 方式 1: 克隆时自动初始化 submodule (推荐)
git clone --recurse-submodules <main-repo-url> conversion-workflow-creator
cd conversion-workflow-creator

# 方式 2: 分步执行
git clone <main-repo-url> conversion-workflow-creator
cd conversion-workflow-creator
git submodule update --init --recursive
```

**Submodule 说明**:
- `lexicon/`: 词库数据源 (https://github.com/skrik2/lexicon.git, main 分支)
- `imewlconverter/`: 转换引擎源码 (https://github.com/studyzy/imewlconverter.git)

如果已克隆但未初始化 submodule,运行:
```bash
git submodule update --init --recursive
```

### 3. 准备预编译 DLL (可选,推荐)

为了加速首次运行,可以提前准备预编译 DLL 文件:

```bash
# 创建预编译 DLL 目录
mkdir -p imewlconverter_publish

# 方式 1: 从 imewlconverter Releases 下载 (推荐)
# 访问 https://github.com/studyzy/imewlconverter/releases
# 下载最新版本,提取 DLL 文件到 imewlconverter_publish/

# 方式 2: 从已构建的 imewlconverter 复制
# 如果已在其他位置构建过,可复制预编译输出:
cp -r imewlconverter/src/ImeWlConverterCmd/bin/Release/net8.0/* imewlconverter_publish/

# 验证 DLL 文件
ls imewlconverter_publish/*.dll
# 应该看到 "深蓝词库转换.dll" 或 "ImeWlConverterCmd.dll"
```

**注意**: 如果跳过此步骤,脚本首次运行时会自动从源码构建 (需要 dotnet SDK),可能需要更长时间。

### 4. 运行转换

```bash
# 基础用法 (使用默认目录)
uv run --no-project convert_workflow.py

# 自定义输入输出目录
uv run --no-project convert_workflow.py --lexicon-dir ./lexicon --output-dir ./output

# 指定自定义预编译 DLL 目录
uv run --no-project convert_workflow.py --prebuilt-dir ./custom_dll_path

# 详细输出模式
uv run --no-project convert_workflow.py --verbose

# 保留中间文件用于调试
uv run --no-project convert_workflow.py --keep-temp

# 组合使用多个参数
uv run --no-project convert_workflow.py --lexicon-dir ./lexicon --prebuilt-dir ./my_dlls --verbose

# 查看所有选项
uv run --no-project convert_workflow.py --help
```

> **注意**: 脚本包含 `uv` 脚本元数据 (`/// script` 标记),支持直接使用 `uv run` 执行。

## 命令行选项

| 选项                   | 说明                  | 默认值                       |
|------------------------|----------------------|-----------------------------|
| `--lexicon-dir PATH`   | 输入词库目录          | `./lexicon`                 |
| `--output-dir PATH`    | 输出目录              | `./output`                  |
| `--imewl-dir PATH`     | imewlconverter 目录   | `./imewlconverter`          |
| `--prebuilt-dir PATH`  | 预编译 DLL 目录       | `./imewlconverter_publish`  |
| `--keep-temp`          | 保留临时文件          | False                       |
| `--verbose, -v`        | 显示详细输出          | False                       |
| `--help`               | 显示帮助信息          | -                           |

### --prebuilt-dir 参数详解

`--prebuilt-dir` 指定预编译 DLL 的搜索目录,用于优化构建性能。

**工作流程**:
1. 脚本在指定目录查找预编译 DLL (`深蓝词库转换.dll` 或 `ImeWlConverterCmd.dll`)
2. 找到则直接使用,跳过构建步骤 ⚡
3. 未找到则自动从源码构建 (需要 dotnet SDK)

**使用示例**:
```bash
# 使用默认目录 (./imewlconverter_publish)
uv run --no-project convert_workflow.py

# 指定自定义 DLL 目录
uv run --no-project convert_workflow.py --prebuilt-dir /usr/local/imewl_dlls

# 使用 imewlconverter 的构建输出
uv run --no-project convert_workflow.py --prebuilt-dir ./imewlconverter/src/ImeWlConverterCmd/bin/Release/net8.0
```

**提示**: 如果目录不存在或无有效 DLL,脚本自动降级到源码构建模式。

## JSON 词库格式

输入的 JSON 词库文件应遵循以下格式:

```json
{
  "token": "词汇文本",
  "encode": [["pin", "yin", "bian", "ma"]],
  "error_encode": [],
  "textfreq": 0,
  "pronfreq": [0],
  "note": ""
}
```

### 字段说明

- `token`: 词汇文本(中文或其他字符)
- `encode`: 拼音编码数组,支持多音字(二维数组)
- `error_encode`: 错误编码(可选,通常为空)
- `textfreq`: 文本频率(可选,默认 0)
- `pronfreq`: 发音频率数组(可选,默认 [0])
- `note`: 备注信息(可选)

## 工作原理

### 两阶段转换流程

```
lexicon/大词库.json
    ↓
[Stage 1: JSON → Sogou TXT]
(使用 json_to_sogou.py)
    ↓
temp/大词库.txt
    ↓
[Stage 2: TXT → MS Pinyin DAT]
(使用 imewlconverter: -i:sgpy -o:win10mspyss)
    ↓
Win10微软拼音自学习词库0.dat (固定输出位置)
    ↓
[移动到目标位置]
    ↓
output/大词库.dat
    ↓
[清理临时文件]
    ↓
删除 temp/大词库.txt
清理编号文件 (Win10微软拼音自学习词库*.dat)
```

### 详细执行步骤

1. **环境检查**: 验证 `dotnet` 命令和 `imewlconverter` 目录可用性
2. **智能构建工具**:
   - 优先查找预编译 DLL (`imewlconverter_publish/深蓝词库转换.dll` 或 `imewlconverter_publish/ImeWlConverterCmd.dll`)
   - 如果未找到预编译文件,则从源码构建(`dotnet build --configuration Release`)
3. **批量转换**: 递归处理所有 JSON 文件(自动跳过 `.git` 目录)
4. **保持目录结构**: 输出目录树完全镜像输入目录树
5. **线程安全清理**:
   - 删除中间 `.txt` 文件(除非使用 `--keep-temp`)
   - 清理 imewlconverter 生成的固定位置编号文件
   - 移动最终 `.dat` 文件到正确的输出位置

## 输出示例

### 成功执行的输出

```
=== 词库转换工作流 ===

[INFO] 检查依赖...
  ✓ dotnet SDK 版本: 8.0.100
  ✓ imewlconverter 目录: D:\...\imewlconverter
  ✓ 项目文件: D:\...\ImeWlConverterCmd.csproj
[SUCCESS] 依赖检查完成
[INFO] 准备 imewlconverter...
[SUCCESS] 找到预编译文件: D:\...\imewlconverter_publish\深蓝词库转换.dll

[INFO] 查找 JSON 文件: D:\...\lexicon
[INFO] 找到 112 个 JSON 文件

开始批量转换...

[1/112] 大词库.json
  [INFO]   转换: 大词库.json
  [INFO]     Stage 1: JSON → TXT
  [INFO]       转换 15000/15000 条词条
  [INFO]     Stage 2: TXT → DAT
  [INFO]       已保存到: 大词库.dat
  [INFO]     已清理临时文件: 大词库.txt
  [SUCCESS] ✓ 大词库.dat

[2/112] 专业性词汇/IT.json
  [INFO]   转换: 专业性词汇/IT.json
  [INFO]     Stage 1: JSON → TXT
  [INFO]       转换 5200/5200 条词条
  [INFO]     Stage 2: TXT → DAT
  [INFO]       已保存到: IT.dat
  [INFO]     已清理临时文件: IT.txt
  [SUCCESS] ✓ 专业性词汇/IT.dat

...

[INFO] 清理临时目录: D:\...\temp
[SUCCESS] 临时目录已清理

=== 转换完成 ===

总文件数:   112
成功转换:   112
转换失败:   0
输出目录:   D:\...\output

✓ 所有文件转换成功!
```

> **提示**: 使用 `--verbose` 标志可查看上述详细输出,默认模式仅显示关键进度信息。

## 故障排除

### 问题 1: `dotnet` 命令未找到

**错误信息**:
```
[ERROR] dotnet 命令未找到,请安装 .NET SDK
```

**解决方案**:
```bash
# Windows
# 从 https://dotnet.microsoft.com/download 下载并安装 .NET SDK 8.0+

# Linux (Ubuntu/Debian)
sudo apt update
sudo apt install dotnet-sdk-8.0

# macOS (Homebrew)
brew install dotnet-sdk

# 验证安装
dotnet --version  # 应显示 8.0.x 或更高版本
```

### 问题 2: imewlconverter 目录或项目文件未找到

**错误信息**:
```
[ERROR] imewlconverter 目录未找到: ./imewlconverter
[ERROR] 项目文件未找到: .../ImeWlConverterCmd.csproj
```

**解决方案**:
```bash
# 确保已克隆 imewlconverter 仓库
git clone https://github.com/studyzy/imewlconverter.git

# 或使用 --imewl-dir 指定自定义路径
uv run --no-project convert_workflow.py --imewl-dir /path/to/imewlconverter
```

### 问题 3: 构建失败 (未找到预编译 DLL)

**错误信息**:
```
[INFO] 未找到预编译文件,尝试构建...
[ERROR] 构建失败: ...
```

**解决方案**:
```bash
# 手动测试构建
cd imewlconverter
dotnet build --configuration Release ./src/ImeWlConverterCmd

# 检查是否有编译错误
# 如果成功,DLL 应生成在 src/ImeWlConverterCmd/bin/Release/net8.0/

# 或者,使用预编译版本
# 从 imewlconverter 仓库的 Releases 或 imewlconverter_publish/ 目录获取
```

### 问题 4: Stage 1 (JSON → TXT) 转换失败

**错误信息**:
```
[ERROR]     Stage 1 失败: ...
```

**解决方案**:
```bash
# 检查 JSON 文件格式是否正确(跨平台)
python -m json.tool lexicon/your-file.json

# 或使用管道(Linux/macOS)
cat lexicon/your-file.json | python -m json.tool

# 确保 JSON 包含必需字段: token, encode
# 使用详细模式查看具体错误
uv run --no-project convert_workflow.py --verbose --keep-temp
```

### 问题 5: Stage 2 (TXT → DAT) 转换失败

**错误信息**:
```
[ERROR]     Stage 2 失败: ...
[ERROR]    转换失败: 未在固定位置生成输出文件
```

**解决方案**:
```bash
# 保留临时文件进行调试
uv run --no-project convert_workflow.py --keep-temp --verbose

# 检查生成的 .txt 文件格式(应为搜狗拼音格式)
cat temp/your-file.txt

# 手动测试 imewlconverter (使用英文名 DLL,更通用)
dotnet imewlconverter_publish/ImeWlConverterCmd.dll -i:sgpy /path/to/temp/file.txt -o:win10mspyss /path/to/output.dat

# 或使用中文名 DLL
dotnet imewlconverter_publish/深蓝词库转换.dll -i:sgpy /path/to/temp/file.txt -o:win10mspyss /path/to/output.dat

# 检查 imewlconverter 输出
# 确保 dotnet 有文件写入权限
```

### 问题 6: 权限错误

**错误信息**:
```
[ERROR] 移动文件失败: [Errno 13] Permission denied
[WARNING] 清理临时文件失败: [Errno 13] Permission denied
```

**解决方案**:
```bash
# 确保对 output/ 和 temp/ 目录有写入权限
# Linux/macOS
chmod -R u+w output temp

# Windows: 右键目录 → 属性 → 取消"只读",或使用管理员权限运行
```

### 调试技巧

```bash
# 保留所有中间文件并显示详细日志
uv run --no-project convert_workflow.py --keep-temp --verbose

# 只转换单个文件进行测试(手动复制 JSON 文件到临时目录)
mkdir test-lexicon
cp lexicon/your-file.json test-lexicon/
uv run --no-project convert_workflow.py --lexicon-dir test-lexicon --output-dir test-output --verbose

# 检查生成的中间文件
# Linux/macOS
ls -lh temp/
file temp/*.txt
head -20 temp/*.txt

# Windows (PowerShell)
Get-ChildItem temp/ | Format-Table -AutoSize
Get-Content temp/*.txt -Head 20
```

## 技术细节

### 智能构建系统

脚本实现了智能 DLL 查找和构建机制:

1. **预编译 DLL 优先**: 在 `--prebuilt-dir` 指定的目录(默认: `./imewlconverter_publish`)中按优先级查找
   - `深蓝词库转换.dll` (中文名称,优先)
   - `ImeWlConverterCmd.dll` (英文名称)
   - 可通过 `--prebuilt-dir` 参数指定自定义目录

2. **自动源码构建**: 如果预编译文件不存在
   - 执行 `dotnet build --configuration Release`
   - 自动定位生成的 DLL 文件 (`bin/Release/**/ImeWlConverterCmd.dll`)

3. **容错机制**: 如果两者都失败,脚本会清晰报告错误并退出

### 文件清理机制

- **中间 TXT 文件**: 每个文件转换后立即清理(线程安全)
- **固定位置编号文件**: 清理 imewlconverter 生成的 `Win10微软拼音自学习词库*.dat`
- **临时目录**: 所有转换完成后,可选删除整个 `temp/` 目录(`--keep-temp` 保留)

### 依赖说明

#### Python 依赖
- **标准库**: `argparse`, `pathlib`, `subprocess`, `shutil`, `sys`, `glob`
- **第三方依赖**: 无(零外部 pip 包)

#### 外部工具依赖
- **.NET SDK 8.0+**: 运行 imewlconverter 必需
- **imewlconverter**: 开源词库转换工具(Apache-2.0),支持 50+ 输入法格式

## 许可证

本项目使用的工具:

- **imewlconverter**: [Apache-2.0 License](https://github.com/studyzy/imewlconverter/blob/master/LICENSE)
- **convert_workflow.py**: (根据项目需要设置许可证)
- **lexicon 词库**: (根据实际情况填写)

## 相关链接

- [imewlconverter GitHub](https://github.com/studyzy/imewlconverter)
- [.NET SDK 下载](https://dotnet.microsoft.com/download)
- [uv 包管理器](https://docs.astral.sh/uv/)
- [Windows 10 微软拼音自学习词库格式](https://github.com/studyzy/imewlconverter/wiki)

---

## 贡献与支持

如有问题或建议,欢迎:
- 提交 GitHub Issue
- 发起 Pull Request
- 改进文档或代码

## 更新日志

### v1.0.0 (当前版本)
- ✅ 完整的两阶段转换工作流
- ✅ 智能构建系统(预编译/源码构建)
- ✅ 线程安全的文件清理机制
- ✅ 彩色日志和详细错误报告
- ✅ 零 Python 第三方依赖
- ✅ uv 脚本元数据支持
