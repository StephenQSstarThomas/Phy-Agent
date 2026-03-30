"""File operation and shell execution tools.

All tools return structured dicts with a 'status' field ('success' or 'error').
Paths are normalized to absolute. Output is truncated for safety.
"""

import os
import subprocess

MAX_OUTPUT_CHARS = 200_000
MAX_LINE_CHARS = 2000
MAX_DISPLAY_LINES = 2000


def read_file(file_path: str) -> dict:
    """Read the contents of a file and return it with line numbers.

    Args:
        file_path: Absolute or relative path to the file to read.

    Returns:
        dict with status, file_path, content, and line_count.
    """
    try:
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            return {"status": "error", "error": f"File not found: {file_path}"}
        if os.path.isdir(file_path):
            return {"status": "error", "error": f"Path is a directory, not a file: {file_path}"}

        with open(file_path, "r", encoding="utf-8") as f:
            raw_lines = f.readlines()

        if not raw_lines:
            return {
                "status": "success",
                "file_path": file_path,
                "content": "(empty file)",
                "line_count": 0,
            }

        # Format with line numbers, truncate long lines
        formatted = []
        display_count = min(len(raw_lines), MAX_DISPLAY_LINES)
        for i in range(display_count):
            line = raw_lines[i].rstrip("\n")
            if len(line) > MAX_LINE_CHARS:
                line = line[:MAX_LINE_CHARS] + " [truncated]"
            formatted.append(f"{i + 1}\t{line}")

        content = "\n".join(formatted)
        if len(raw_lines) > MAX_DISPLAY_LINES:
            content += f"\n... [{len(raw_lines) - MAX_DISPLAY_LINES} more lines not shown]"

        # Final truncation safety
        if len(content) > MAX_OUTPUT_CHARS:
            content = content[:MAX_OUTPUT_CHARS] + "\n[output truncated]"

        return {
            "status": "success",
            "file_path": file_path,
            "content": content,
            "line_count": len(raw_lines),
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def write_file(file_path: str, content: str) -> dict:
    """Write content to a file, creating parent directories if needed.

    Args:
        file_path: Absolute or relative path to the file to write.
        content: The text content to write.

    Returns:
        dict with status, file_path, message, and line_count.
    """
    try:
        file_path = os.path.abspath(file_path)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        line_count = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
        return {
            "status": "success",
            "file_path": file_path,
            "message": f"Successfully wrote {line_count} lines to {file_path}",
            "line_count": line_count,
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def edit_file(file_path: str, old_text: str, new_text: str) -> dict:
    """Replace a specific text segment in a file. The old_text must appear exactly once.

    Args:
        file_path: Absolute or relative path to the file to edit.
        old_text: The exact text to find and replace. Must be unique in the file.
        new_text: The replacement text.

    Returns:
        dict with status, file_path, and message.
    """
    try:
        if not old_text:
            return {"status": "error", "error": "old_text cannot be empty."}
        if old_text == new_text:
            return {"status": "error", "error": "old_text and new_text are identical. No change needed."}

        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            return {"status": "error", "error": f"File not found: {file_path}"}

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        count = content.count(old_text)
        if count == 0:
            return {"status": "error", "error": "old_text not found in file. Check for exact match including whitespace."}
        if count > 1:
            return {
                "status": "error",
                "error": f"old_text found {count} times. Provide a larger, unique context string.",
            }

        new_content = content.replace(old_text, new_text, 1)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return {
            "status": "success",
            "file_path": file_path,
            "message": f"Successfully replaced text in {file_path}",
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def bash_execute(command: str, working_dir: str) -> dict:
    """Execute a shell command and return its output.

    Args:
        command: The shell command to execute.
        working_dir: The working directory for command execution.

    Returns:
        dict with status, exit_code, stdout, stderr.
    """
    timeout = 120
    try:
        working_dir = os.path.abspath(working_dir)
        if not os.path.isdir(working_dir):
            return {"status": "error", "error": f"Working directory not found: {working_dir}"}

        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=working_dir,
        )

        stdout = result.stdout
        stderr = result.stderr
        if len(stdout) > MAX_OUTPUT_CHARS:
            stdout = stdout[:MAX_OUTPUT_CHARS] + "\n[stdout truncated]"
        if len(stderr) > MAX_OUTPUT_CHARS:
            stderr = stderr[:MAX_OUTPUT_CHARS] + "\n[stderr truncated]"

        return {
            "status": "success" if result.returncode == 0 else "error",
            "exit_code": result.returncode,
            "stdout": stdout,
            "stderr": stderr,
        }
    except subprocess.TimeoutExpired:
        return {"status": "error", "error": f"Command timed out after {timeout}s: {command}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def list_directory(dir_path: str) -> dict:
    """List files and directories at the given path.

    Args:
        dir_path: Absolute or relative path to the directory.

    Returns:
        dict with status, dir_path, and entries list.
    """
    try:
        dir_path = os.path.abspath(dir_path)
        if not os.path.isdir(dir_path):
            return {"status": "error", "error": f"Not a directory: {dir_path}"}

        entries = []
        for name in sorted(os.listdir(dir_path)):
            full = os.path.join(dir_path, name)
            kind = "dir" if os.path.isdir(full) else "file"
            size = os.path.getsize(full) if os.path.isfile(full) else None
            entries.append({"name": name, "type": kind, "size": size})

        return {
            "status": "success",
            "dir_path": dir_path,
            "entries": entries,
            "count": len(entries),
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}
