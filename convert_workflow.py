#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.8"
# ///
"""Complete conversion workflow: JSON → Sogou TXT → MS Pinyin DAT.

This script orchestrates the full lexicon conversion pipeline:
1. Check dependencies (dotnet SDK and imewlconverter)
2. Build imewlconverter if needed
3. Convert JSON → TXT (Sogou format)
4. Convert TXT → DAT (MS Pinyin format)
5. Clean up intermediate files

Usage:
    uv run convert_workflow.py [OPTIONS]

Examples:
    uv run convert_workflow.py
    uv run convert_workflow.py --lexicon-dir ./lexicon --output-dir ./output
    uv run convert_workflow.py --keep-temp --verbose
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

# Import the JSON to Sogou converter
from json_to_sogou import convert_json_to_sogou


## ---
## ANSI color codes for terminal output
## ---
class Colors:
    """ANSI color codes for terminal output."""
    BLUE = "\033[94m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def log_info(message: str, verbose: bool = True) -> None:
    """Log informational message in blue.

    Args:
        message: The message to log
        verbose: Whether to display the message
    """
    if verbose:
        print(f"{Colors.BLUE}[INFO]{Colors.RESET} {message}")


def log_success(message: str) -> None:
    """Log success message in green.

    Args:
        message: The message to log
    """
    print(f"{Colors.GREEN}[SUCCESS]{Colors.RESET} {message}")


def log_warning(message: str) -> None:
    """Log warning message in yellow.

    Args:
        message: The message to log
    """
    print(f"{Colors.YELLOW}[WARNING]{Colors.RESET} {message}")


def log_error(message: str) -> None:
    """Log error message in red.

    Args:
        message: The message to log
    """
    print(f"{Colors.RED}[ERROR]{Colors.RESET} {message}", file=sys.stderr)


def check_dependencies(imewl_dir: Path, verbose: bool = False) -> bool:
    """Check if required dependencies are available.

    Args:
        imewl_dir: Path to imewlconverter directory
        verbose: Whether to display verbose output

    Returns:
        True if all dependencies are available, False otherwise
    """
    log_info("检查依赖...", verbose)

    # Check dotnet command
    try:
        result = subprocess.run(
            ["dotnet", "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            log_error("dotnet SDK 不可用,请安装 .NET SDK")
            return False
        log_info(f"  ✓ dotnet SDK 版本: {result.stdout.strip()}", verbose)
    except FileNotFoundError:
        log_error("dotnet 命令未找到,请安装 .NET SDK")
        return False

    # Check imewlconverter directory
    if not imewl_dir.exists():
        log_error(f"imewlconverter 目录未找到: {imewl_dir}")
        return False
    log_info(f"  ✓ imewlconverter 目录: {imewl_dir}", verbose)

    # Check project file
    project_file = imewl_dir / "src" / "ImeWlConverterCmd" / "ImeWlConverterCmd.csproj"
    if not project_file.exists():
        log_error(f"项目文件未找到: {project_file}")
        return False
    log_info(f"  ✓ 项目文件: {project_file}", verbose)

    log_success("依赖检查完成")
    return True


def build_imewlconverter(
    imewl_dir: Path,
    prebuilt_dir: Path,
    verbose: bool = False
) -> Optional[Path]:
    """Build imewlconverter or use prebuilt DLL.

    Args:
        imewl_dir: Path to the imewlconverter source repository
        prebuilt_dir: Path to prebuilt DLL directory (absolute path)
        verbose: Whether to display verbose build output

    Returns:
        Path to the DLL file (prebuilt or built), or None if both failed

    Raises:
        subprocess.CalledProcessError: If dotnet build fails
    """
    log_info("准备 imewlconverter...", verbose)

    ## ---
    ## First, try to use prebuilt DLL from prebuilt_dir
    ## This avoids the need to build from source, which requires dotnet SDK
    ## Supports both Chinese and English DLL filenames for compatibility
    ## ---
    prebuilt_candidates = [
        prebuilt_dir / "深蓝词库转换.dll",  # 中文名称
        prebuilt_dir / "ImeWlConverterCmd.dll",  # 英文名称
    ]

    for prebuilt_dll in prebuilt_candidates:
        if prebuilt_dll.exists():
            log_success(f"找到预编译文件: {prebuilt_dll}")
            return prebuilt_dll

    ## ---
    ## If no prebuilt DLL found, try building from source
    ## ---
    log_info(f"未找到预编译文件 (查找路径: {prebuilt_dir}),尝试构建...", verbose)

    project_path = imewl_dir / "src" / "ImeWlConverterCmd"

    try:
        # Run dotnet build
        result = subprocess.run(
            ["dotnet", "build", "--configuration", "Release", str(project_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            cwd=str(imewl_dir),
        )

        if result.returncode != 0:
            log_error("构建失败:")
            log_error(result.stderr)
            return None

        if verbose and result.stdout:
            print(result.stdout)

        # Find the DLL file
        dll_pattern = project_path / "bin" / "Release" / "**" / "ImeWlConverterCmd.dll"
        dll_files = list(project_path.glob("bin/Release/**/ImeWlConverterCmd.dll"))

        if not dll_files:
            log_error("未找到生成的 DLL 文件")
            return None

        dll_path = dll_files[0]
        log_success(f"构建成功: {dll_path}")
        return dll_path

    except Exception as e:
        log_error(f"构建过程出错: {e}")
        return None


def convert_single_file(
    json_path: Path,
    dll_path: Path,
    lexicon_dir: Path,
    output_dir: Path,
    temp_dir: Path,
    verbose: bool = False,
) -> bool:
    """Convert a single JSON file through the complete workflow.

    Args:
        json_path: Path to input JSON file
        dll_path: Path to ImeWlConverterCmd.dll
        lexicon_dir: Base lexicon directory (for calculating relative paths)
        output_dir: Output directory for final .dat files
        temp_dir: Temporary directory for intermediate .txt files
        verbose: Whether to display verbose output

    Returns:
        True if conversion succeeded, False otherwise
    """
    try:
        # Calculate relative path to preserve directory structure
        rel_path = json_path.relative_to(lexicon_dir)
        temp_file = temp_dir / rel_path.with_suffix(".txt")
        output_file = output_dir / rel_path.with_suffix(".dat")

        # Create necessary subdirectories
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        log_info(f"  转换: {rel_path}", verbose)

        ## ---
        ## Stage 1: JSON → Sogou TXT
        ## ---
        log_info(f"    Stage 1: JSON → TXT", verbose)
        try:
            total, converted = convert_json_to_sogou(json_path, temp_file)
            log_info(f"      转换 {converted}/{total} 条词条", verbose)
        except Exception as e:
            log_error(f"    Stage 1 失败: {e}")
            return False

        ## ---
        ## Stage 2: Sogou TXT → MS Pinyin DAT
        ## Win10 微软拼音格式总是输出到固定位置,需要在转换后移动文件
        ## ---
        log_info(f"    Stage 2: TXT → DAT", verbose)

        # Win10 微软拼音格式的固定输出路径
        fixed_output = dll_path.parent / "Win10微软拼音自学习词库0.dat"

        # 删除旧的固定输出文件(如果存在),确保线程安全
        if fixed_output.exists():
            try:
                fixed_output.unlink()
                log_info(f"      已删除旧的固定输出文件", verbose)
            except Exception as e:
                log_warning(f"      删除旧文件失败: {e}")

        try:
            result = subprocess.run(
                [
                    "dotnet",
                    str(dll_path),
                    "-i:sgpy",
                    str(temp_file),
                    "-o:win10mspyss",
                    str(output_file),  # 此参数可能被忽略,但仍需提供
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )

            if result.returncode != 0:
                log_error(f"    Stage 2 失败:")
                log_error(f"      {result.stderr}")
                return False

            if verbose and result.stdout:
                # Show relevant output lines
                for line in result.stdout.splitlines():
                    if "成功" in line or "完成" in line or "导入" in line:
                        log_info(f"      {line.strip()}", verbose)

            # 检查固定位置的输出文件是否生成
            if not fixed_output.exists():
                log_error(f"    转换失败: 未在固定位置生成输出文件 {fixed_output}")
                return False

            # 移动文件到目标位置
            try:
                # 确保输出目录存在(虽然前面已经创建,但这里再次确认)
                output_file.parent.mkdir(parents=True, exist_ok=True)

                # 移动文件
                shutil.move(str(fixed_output), str(output_file))
                log_info(f"      已保存到: {output_file.name}", verbose)

                # 清理其他可能生成的编号文件 (Win10微软拼音自学习词库*.dat)
                try:
                    import glob
                    pattern = str(dll_path.parent / "Win10微软拼音自学习词库*.dat")
                    for leftover_file in glob.glob(pattern):
                        Path(leftover_file).unlink()
                        if verbose:
                            log_info(f"      已清理编号文件: {Path(leftover_file).name}", verbose)
                except Exception:
                    pass  # 忽略清理错误,不影响主流程

            except Exception as e:
                log_error(f"    移动文件失败: {e}")
                return False

        except Exception as e:
            log_error(f"    Stage 2 失败: {e}")
            return False

        ## ---
        ## Cleanup: Remove intermediate .txt file
        ## ---
        try:
            temp_file.unlink()
            log_info(f"    已清理临时文件: {temp_file.name}", verbose)
        except Exception as e:
            log_warning(f"    清理临时文件失败: {e}")

        log_success(f"  ✓ {rel_path.with_suffix('.dat')}")
        return True

    except Exception as e:
        log_error(f"  转换失败 {json_path.name}: {e}")
        return False


def find_json_files(lexicon_dir: Path) -> List[Path]:
    """Find all JSON files in the lexicon directory, excluding .git.

    Args:
        lexicon_dir: Base lexicon directory

    Returns:
        List of JSON file paths
    """
    json_files = []
    for json_file in lexicon_dir.rglob("*.json"):
        # Skip files in .git directory
        if ".git" in json_file.parts:
            continue
        json_files.append(json_file)
    return sorted(json_files)


def main() -> int:
    """Main entry point for the workflow script.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    parser = argparse.ArgumentParser(
        description="完整的词库转换工作流: JSON → Sogou TXT → MS Pinyin DAT",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 使用默认目录
  uv run convert_workflow.py

  # 指定自定义目录
  uv run convert_workflow.py --lexicon-dir ./my-lexicon --output-dir ./my-output

  # 保留临时文件并显示详细输出
  uv run convert_workflow.py --keep-temp --verbose
        """,
    )

    parser.add_argument(
        "--lexicon-dir",
        type=Path,
        default=Path("./lexicon"),
        help="词库目录路径 (默认: ./lexicon)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("./output"),
        help="输出目录路径 (默认: ./output)",
    )
    parser.add_argument(
        "--imewl-dir",
        type=Path,
        default=Path("./imewlconverter"),
        help="imewlconverter 目录路径 (默认: ./imewlconverter)",
    )
    parser.add_argument(
        "--prebuilt-dir",
        type=Path,
        default=Path("./imewlconverter_publish"),
        help="预编译 DLL 目录路径 (默认: ./imewlconverter_publish)",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="保留临时文件",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="显示详细输出",
    )

    args = parser.parse_args()

    # Convert to absolute paths
    lexicon_dir = args.lexicon_dir.resolve()
    output_dir = args.output_dir.resolve()
    imewl_dir = args.imewl_dir.resolve()
    prebuilt_dir = args.prebuilt_dir.resolve()
    temp_dir = Path("./temp").resolve()

    print(f"{Colors.BOLD}=== 词库转换工作流 ==={Colors.RESET}\n")

    ## ---
    ## Step 1: Check dependencies
    ## ---
    if not check_dependencies(imewl_dir, args.verbose):
        return 1

    ## ---
    ## Step 2: Build imewlconverter
    ## ---
    dll_path = build_imewlconverter(imewl_dir, prebuilt_dir, args.verbose)
    if dll_path is None:
        return 1

    ## ---
    ## Step 3: Find all JSON files
    ## ---
    log_info(f"\n查找 JSON 文件: {lexicon_dir}", args.verbose)
    if not lexicon_dir.exists():
        log_error(f"词库目录不存在: {lexicon_dir}")
        return 1

    json_files = find_json_files(lexicon_dir)
    if not json_files:
        log_warning("未找到 JSON 文件")
        return 0

    log_info(f"找到 {len(json_files)} 个 JSON 文件\n", args.verbose)

    ## ---
    ## Step 4: Convert all files
    ## ---
    print(f"{Colors.BOLD}开始批量转换...{Colors.RESET}\n")

    success_count = 0
    failed_files = []

    for idx, json_file in enumerate(json_files, 1):
        print(f"[{idx}/{len(json_files)}] {json_file.relative_to(lexicon_dir)}")

        if convert_single_file(
            json_file,
            dll_path,
            lexicon_dir,
            output_dir,
            temp_dir,
            args.verbose,
        ):
            success_count += 1
        else:
            failed_files.append(json_file.relative_to(lexicon_dir))

        print()  # Empty line between files

    ## ---
    ## Step 5: Cleanup temp directory if requested
    ## ---
    if not args.keep_temp and temp_dir.exists():
        log_info(f"清理临时目录: {temp_dir}", args.verbose)
        try:
            shutil.rmtree(temp_dir)
            log_success("临时目录已清理")
        except Exception as e:
            log_warning(f"清理临时目录失败: {e}")

    ## ---
    ## Step 6: Print final report
    ## ---
    print(f"\n{Colors.BOLD}=== 转换完成 ==={Colors.RESET}\n")
    print(f"总文件数:   {len(json_files)}")
    print(f"成功转换:   {Colors.GREEN}{success_count}{Colors.RESET}")
    print(f"转换失败:   {Colors.RED}{len(failed_files)}{Colors.RESET}")
    print(f"输出目录:   {output_dir}")

    if failed_files:
        print(f"\n{Colors.RED}失败的文件:{Colors.RESET}")
        for file in failed_files:
            print(f"  - {file}")
        return 1

    print(f"\n{Colors.GREEN}✓ 所有文件转换成功!{Colors.RESET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
