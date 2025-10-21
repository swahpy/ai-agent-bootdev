import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from functions.get_files_info import (
    get_file_content,
    get_files_info,
    run_python_file,
    schema_get_file_content,
    schema_get_files_info,
    schema_run_python_file,
    schema_write_file,
    write_file,
)

functions_map = {
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
    "run_python_file": run_python_file,
    "write_file": write_file,
}


def call_function(function_call_part, verbose=False):
    if verbose:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    # Here you would implement the actual function calling logic
    function_name = function_call_part.name
    if function_name not in functions_map:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={"error": f"Unknown function: {function_name}"},
                )
            ],
        )
    else:
        args = function_call_part.args or {}
        args.update({"working_directory": "./calculator"})
        print("Calling function with args:", args)
        function_result = functions_map[function_name](**args)
        print("Function result:", function_result)
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={"result": function_result},
                )
            ],
        )

    # For demonstration, we just return a mock response
    print(f" - Calling function: {function_call_part.name}")


def main():
    # validate and extract prompt from arguments
    args = sys.argv
    if len(args) < 2:
        print("A prompt argument has to be provided!")
        sys.exit(1)
    user_prompt = args[1]

    load_dotenv()

    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    messages = [types.Content(role="user", parts=[types.Part(text=user_prompt)])]
    system_prompt = """You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

 All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons."
"""

    available_functions = types.Tool(
        function_declarations=[
            schema_get_files_info,
            schema_get_file_content,
            schema_run_python_file,
            schema_write_file,
        ]
    )
    for i in range(20):
        print(f"\n=== Iteration {i + 1} ===")
        try:
            resp = client.models.generate_content(
                model="gemini-2.0-flash-001",
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=[available_functions], system_instruction=system_prompt
                ),
            )

            # check candidates
            if not resp.candidates and not resp.function_calls:
                print("Done!")
                break

            for c in resp.candidates:
                # print(f"Content: {c.content}\n")
                messages.append(c.content)

            if resp.function_calls:
                for f in resp.function_calls:
                    print(f"Processing function call: {f.name}")
                    result = call_function(
                        f, verbose=len(args) > 2 and args[2] == "--verbose"
                    )
                    if not result.parts[0].function_response.response:
                        raise ValueError("Function response is empty")
                    else:
                        messages.append(types.Content(role="user", parts=result.parts))
        except Exception as e:
            print(f"Error during content generation: {e}")
            break

    # check if verbose is enabled
    if len(args) > 2 and args[2] == "--verbose":
        print(f"User prompt: {user_prompt}")
        prompt_tokens = (
            resp.usage_metadata.prompt_token_count if resp.usage_metadata else 0
        )
        response_tokens = (
            resp.usage_metadata.candidates_token_count if resp.usage_metadata else 0
        )
        print(f"Prompt tokens: {prompt_tokens}\nResponse tokens: {response_tokens}\n")


if __name__ == "__main__":
    main()
