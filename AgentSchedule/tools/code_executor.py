import sys
import io
import traceback
import config
from tools.registry import registry, Tool


async def execute_code(code: str):
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    sys.stdout = io.StringIO()
    sys.stderr = io.StringIO()

    try:
        compiled = compile(code, "<agent_code>", "exec")
        exec(compiled)
        stdout = sys.stdout.getvalue()
        stderr = sys.stderr.getvalue()
        result = stdout
        if stderr:
            result += "\n=== STDERR ===\n" + stderr
        if not result.strip():
            result = "(code chay thanh cong, khong co output)"
        if len(result) > config.MAX_TOOL_OUTPUT_LENGTH:
            result = result[:config.MAX_TOOL_OUTPUT_LENGTH] + "\n...(tron)>>"
        return result
    except Exception as e:
        tb = traceback.format_exc()
        return f"Loi: {e}\n{tb}"
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr




registry.register(Tool(
    name="execute_code",
    description="Chay code Python",
    parameters={"code": "Code Python can chay"},
    fn=execute_code,
    requires_approval=True,
))
