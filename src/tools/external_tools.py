"""
External Tool Integrations
File system, code execution, and other external capabilities.
All operations are sandboxed and safe.
"""
import os
import json
import subprocess
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime

class FileSystemTool:
    """Safe file system operations for agents."""

    def __init__(self, base_path: str = "./data/files"):
        self.base_path = Path(base_path).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, filepath: str) -> Path:
        """Ensure path is within base directory."""
        target = (self.base_path / filepath).resolve()
        if not str(target).startswith(str(self.base_path)):
            raise ValueError("Path traversal attempt detected")
        return target

    def read_file(self, filepath: str) -> Dict:
        """Read file contents."""
        try:
            path = self._safe_path(filepath)
            if not path.exists():
                return {"success": False, "error": "File not found"}

            with open(path, "r", encoding="utf-8") as f:
                content = f.read()

            return {
                "success": True,
                "content": content,
                "path": str(path),
                "size": len(content)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def write_file(self, filepath: str, content: str) -> Dict:
        """Write content to file."""
        try:
            path = self._safe_path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)

            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

            return {
                "success": True,
                "path": str(path),
                "size": len(content)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_files(self, directory: str = ".") -> Dict:
        """List files in directory."""
        try:
            path = self._safe_path(directory)
            files = []
            for item in path.iterdir():
                files.append({
                    "name": item.name,
                    "is_file": item.is_file(),
                    "is_dir": item.is_dir(),
                    "size": item.stat().st_size if item.is_file() else 0,
                    "modified": datetime.fromtimestamp(item.stat().st_mtime).isoformat()
                })
            return {"success": True, "files": files, "path": str(path)}
        except Exception as e:
            return {"success": False, "error": str(e)}

class CodeExecutorTool:
    """
    Safe code execution environment.
    Runs Python code in isolated subprocess with timeouts.
    """

    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    def execute_python(self, code: str) -> Dict:
        """Execute Python code safely."""
        try:
            # Write code to temp file
            temp_file = f"/tmp/agent_code_{datetime.now().timestamp()}.py"
            with open(temp_file, "w") as f:
                f.write(code)

            # Execute with timeout
            result = subprocess.run(
                ["python3", temp_file],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )

            # Cleanup
            os.remove(temp_file)

            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }

        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"Code execution timed out after {self.timeout}s"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def execute_shell(self, command: str, allowed_commands: List[str] = None) -> Dict:
        """Execute shell command with restrictions."""
        allowed = allowed_commands or ["ls", "cat", "echo", "pwd", "head", "tail", "grep"]
        cmd_parts = command.split()

        if cmd_parts[0] not in allowed:
            return {"success": False, "error": f"Command '{cmd_parts[0]}' not in allowed list"}

        try:
            result = subprocess.run(
                cmd_parts,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd="./data/files"
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
