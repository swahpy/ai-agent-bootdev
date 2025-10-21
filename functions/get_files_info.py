import os
import subprocess

from google.genai.models import types


def _contains_path(parent, child):
    abspath_parent = os.path.abspath(parent)
    abspath_child = os.path.abspath(os.path.join(parent, child))
    if abspath_child.startswith(abspath_parent):
        return abspath_child
    else:
        return None


def get_files_info(working_directory, directory=None):
    if not directory:
        directory = "."
    try:
        abspath_directory = _contains_path(working_directory, directory)
        if not abspath_directory:
            return (
                f'Error: Cannot list "{directory}" as it is outside'
                " the permitted working directory"
            )
        if not os.path.isdir(abspath_directory):
            return f'Error: "{directory}" is not a directory'
        contents = os.listdir(abspath_directory)
        files_info = []
        for c in contents:
            c_path = os.path.join(abspath_directory, c)
            if c.startswith("__") or c.startswith("."):
                continue
            files_info.append(
                f"- {c}: file_size={os.path.getsize(c_path)} bytes, is_dir={os.path.isdir(c_path)}"
            )
        return "\n".join(files_info)
    except Exception as e:
        return f"Error: {e}"


def get_file_content(working_directory, file_path):
    if not file_path:
        return "Error: file_path is None"
    try:
        abspath_file = _contains_path(working_directory, file_path)
        if not abspath_file:
            return (
                f'Error: Cannot read "{file_path}" as it is outside'
                " the permitted working directory"
            )
        elif not os.path.isfile(abspath_file):
            return f'Error: "{file_path}" is a directory, not a file'
        else:
            with open(abspath_file, encoding="utf-8") as f:
                content = f.read()
                return f"{content[:10000] + '[...File "{file_path}" truncated at 10000 characters]' if len(content) > 10000 else content}"
    except Exception as e:
        return f"Error: {e}"


def write_file(working_directory, file_path, content):
    if file_path is None:
        return "Error: file_path is None"
    try:
        abspath_file = _contains_path(working_directory, file_path)
        if abspath_file is None:
            return (
                f'Error: Cannot write to "{file_path}" as '
                "it is outside the permitted working directory"
            )
        # if file_path doesn't exist, create it
        dirname = os.path.dirname(abspath_file)
        if not os.path.exists(dirname):
            os.makedirs(dirname)
        with open(abspath_file, "w") as f:
            f.write(content)
        return (
            f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
        )
    except Exception as ex:
        return f"Error: {ex}"


def run_python_file(working_directory: str, file_path: str, args=[]):
    abs_file_path = _contains_path(working_directory, file_path)
    if abs_file_path is None:
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
    if not os.path.exists(abs_file_path):
        return f'Error: File "{file_path}" not found.'
    if not file_path.endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'
    try:
        res = subprocess.run(
            ["uv", "run", abs_file_path, *args],
            cwd=working_directory,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
        )
        if res.stdout == "" and res.stderr == "":
            return "No output produced."
        suffix = ""
        if res.returncode != 0:
            suffix = f"Process exited with code {res.returncode}"
        return f"STDOUT: {res.stdout}\nSTDERR: {res.stderr}\n{suffix}"
    except Exception as e:
        return f"Error: executing Python file: {e}"


schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, use the working directory itself.",
            )
        },
    ),
)
schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Get content of specified file, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file path to get content from. Return error messages if it isn't a file or is not in work directory",
            )
        },
    ),
)
schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Using uv to run the specified python file, with arguments provided, constrained to the working directory",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="the python script file to run",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                description="List of command line arguments to pass to the Python script",
                items=types.Schema(type=types.Type.STRING),
            ),
        },
    ),
)
schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Write content to specified file, constrained to the working directory",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file path to write content to",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The content to write to the file",
            ),
        },
    ),
)

available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_run_python_file,
        schema_write_file,
    ]
)
