"""The tool-calling loop from Week 1, made reusable.

The idea is the same as week1/agent.py:
  1. the LLM decides which tools to call,
  2. we run the tools and give the results back,
  3. repeat until it stops asking for tools,
  4. then force the final answer into a Pydantic schema.

`run_agent` is for normal (sync) tools. `arun_agent` is the async version,
which MCP tools need (Week 3).
"""
from typing import Type, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

MAX_TOOL_CHARS = 6000  # long tool outputs eat your free-tier token limit, so we cut them


def _clip(text: str) -> str:
    return text if len(text) <= MAX_TOOL_CHARS else text[:MAX_TOOL_CHARS] + "\n...[cut]"


def _final_answer(llm, messages, schema: Type[T]) -> T:
    ask = HumanMessage("Now give your final answer in the required format. Use only what the tools returned.")
    last_error = None
    for _ in range(2):  # structured output sometimes fails once, so try twice
        try:
            return llm.with_structured_output(schema).invoke(messages + [ask])
        except Exception as e:
            last_error = e
    raise RuntimeError(f"The model could not produce a valid {schema.__name__}: {last_error}")


def run_agent(llm, tools, system: str, question: str, schema: Type[T],
              max_steps: int = 8, verbose: bool = True) -> tuple[T, list]:
    """Run the loop with normal tools. Returns (answer, trace)."""
    llm_tools = llm.bind_tools(tools)
    tool_map = {t.name: t for t in tools}
    messages = [SystemMessage(system), HumanMessage(question)]
    trace = []  # every tool call and its result, useful for checking citations

    for _ in range(max_steps):
        ai = llm_tools.invoke(messages)
        messages.append(ai)
        if not ai.tool_calls:
            break
        for call in ai.tool_calls:
            if verbose:
                print(f"  [tool] {call['name']}({call['args']})")
            try:
                result = tool_map[call["name"]].invoke(call["args"])
            except KeyError:
                result = {"error": f"No tool called {call['name']}. Available: {list(tool_map)}"}
            except Exception as e:
                result = {"error": f"{type(e).__name__}: {e}"}
            trace.append({"tool": call["name"], "args": call["args"], "result": result})
            messages.append(ToolMessage(content=_clip(str(result)), tool_call_id=call["id"]))

    return _final_answer(llm, messages, schema), trace


async def arun_agent(llm, tools, system: str, question: str, schema: Type[T],
                     max_steps: int = 8, verbose: bool = True) -> tuple[T, list]:
    """Same loop, but awaits the tools. Use this for MCP tools."""
    llm_tools = llm.bind_tools(tools)
    tool_map = {t.name: t for t in tools}
    messages = [SystemMessage(system), HumanMessage(question)]
    trace = []

    for _ in range(max_steps):
        ai = await llm_tools.ainvoke(messages)
        messages.append(ai)
        if not ai.tool_calls:
            break
        for call in ai.tool_calls:
            if verbose:
                print(f"  [tool] {call['name']}({call['args']})")
            try:
                result = await tool_map[call["name"]].ainvoke(call["args"])
            except KeyError:
                result = {"error": f"No tool called {call['name']}. Available: {list(tool_map)}"}
            except Exception as e:
                result = {"error": f"{type(e).__name__}: {e}"}
            trace.append({"tool": call["name"], "args": call["args"], "result": result})
            messages.append(ToolMessage(content=_clip(str(result)), tool_call_id=call["id"]))

    ask = HumanMessage("Now give your final answer in the required format. Use only what the tools returned.")
    last_error = None
    for _ in range(2):
        try:
            answer = await llm.with_structured_output(schema).ainvoke(messages + [ask])
            return answer, trace
        except Exception as e:
            last_error = e
    raise RuntimeError(f"The model could not produce a valid {schema.__name__}: {last_error}")
