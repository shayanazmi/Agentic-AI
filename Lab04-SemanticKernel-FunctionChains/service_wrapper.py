"""Semantic Kernel Service Wrapper for orchestrating modular data science function chains."""

import json
import os
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = BASE_DIR / "outputs"
VENV_PYTHON = BASE_DIR / ".venv" / "bin" / "python"

# Ensure pressing VS Code's Run button works even if the wrong Python interpreter was active
if (
    __name__ == "__main__"
    and VENV_PYTHON.exists()
    and Path(sys.prefix).resolve() != VENV_PYTHON.parent.parent.resolve()
    and os.environ.get("_LAB04_REEXEC") != "1"
):
    os.environ["_LAB04_REEXEC"] = "1"
    os.execv(str(VENV_PYTHON), [str(VENV_PYTHON), __file__, *sys.argv[1:]])

from dotenv import load_dotenv
from openai import AsyncOpenAI
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
from semantic_kernel.functions import KernelArguments

from plugins import AnalysisPlugin, DataPlugin, ReportPlugin

NVIDIA_NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_NIM_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"


def _load_nvidia_api_key() -> str | None:
    """Search local and parent .env files for a valid NVIDIA_API_KEY."""
    here = Path(__file__).resolve().parent
    for env_path in (here / ".env", here.parent / ".env"):
        if env_path.exists():
            load_dotenv(env_path, override=False)

    api_key = os.getenv("NVIDIA_API_KEY", "").strip()
    if not api_key or api_key.startswith("nvapi-your-"):
        return None
    return api_key


class SemanticKernelServiceWrapper:
    """Coordinates Semantic Kernel setup, plugin registration, and sequential function chaining."""

    def __init__(self, enable_ai: bool = True):
        self.kernel = Kernel()
        self.ai_service_id: str | None = None

        # Optionally attach NVIDIA NIM OpenAI-compatible chat completion if a key is available
        if enable_ai:
            api_key = _load_nvidia_api_key()
            if api_key:
                client = AsyncOpenAI(
                    base_url=NVIDIA_NIM_BASE_URL,
                    api_key=api_key,
                    timeout=12.0,
                    max_retries=0,
                )
                self.ai_service_id = "nvidia_nim"
                self.kernel.add_service(
                    OpenAIChatCompletion(
                        service_id=self.ai_service_id,
                        ai_model_id=NVIDIA_NIM_MODEL,
                        async_client=client,
                    )
                )

        # Register all reusable Python plugins on the Semantic Kernel instance
        self.kernel.add_plugin(DataPlugin(), plugin_name="DataPlugin")
        self.kernel.add_plugin(AnalysisPlugin(), plugin_name="AnalysisPlugin")
        self.kernel.add_plugin(
            ReportPlugin(kernel=self.kernel, ai_service_id=self.ai_service_id),
            plugin_name="ReportPlugin",
        )

    def list_plugins(self) -> dict[str, list[str]]:
        """Return a mapping of registered plugin names to their function names."""
        return {
            plugin_name: sorted(list(plugin.functions.keys()))
            for plugin_name, plugin in self.kernel.plugins.items()
        }

    async def run_function(self, plugin_name: str, function_name: str, **kwargs) -> str:
        """Execute a single Semantic Kernel plugin function via Kernel.invoke()."""
        if plugin_name not in self.kernel.plugins:
            raise ValueError(f"Plugin '{plugin_name}' is not registered.")
        plugin = self.kernel.plugins[plugin_name]
        if function_name not in plugin.functions:
            raise ValueError(f"Function '{function_name}' not found in plugin '{plugin_name}'.")

        arguments = KernelArguments(**kwargs)
        try:
            result = await self.kernel.invoke(
                plugin_name=plugin_name,
                function_name=function_name,
                arguments=arguments,
            )
        except Exception as exc:
            # Unwrap Semantic Kernel's FunctionExecutionException so callers see the exact root error
            if exc.__cause__ is not None:
                raise exc.__cause__ from exc
            raise
        return str(result)

    async def run_chain(
        self,
        steps: list[dict],
        initial_kwargs: dict,
        save_intermediates: bool = True,
        output_dir: str = str(DEFAULT_OUTPUT_DIR),
        run_name: str = "chain",
    ) -> dict:
        """Execute sequential SK functions, passing each output as input to the next step."""
        if not steps:
            raise ValueError("Function chain requires at least one step.")

        trace: list[dict] = []
        current_output: str | None = None
        chain_start = time.perf_counter()

        inter_dir = Path(output_dir) / "intermediates"
        if save_intermediates:
            inter_dir.mkdir(parents=True, exist_ok=True)

        for idx, step in enumerate(steps, start=1):
            plugin_name = step["plugin"]
            function_name = step["function"]
            input_arg = step.get("input_arg")

            # Build arguments: step 1 uses initial_kwargs; subsequent steps receive previous output
            step_kwargs = dict(initial_kwargs) if idx == 1 else {}
            if idx > 1 and input_arg:
                step_kwargs[input_arg] = current_output
            step_kwargs.update(step.get("params", {}))

            step_start = time.perf_counter()
            current_output = await self.run_function(plugin_name, function_name, **step_kwargs)
            duration_ms = round((time.perf_counter() - step_start) * 1000, 2)

            # Parse output to record stage summary and optionally save intermediate snapshot
            parsed = json.loads(current_output)
            if save_intermediates:
                snap_path = inter_dir / f"{run_name}_step{idx}_{function_name}.json"
                snap_path.write_text(current_output, encoding="utf-8")

            trace.append(
                {
                    "step": idx,
                    "plugin": plugin_name,
                    "function": function_name,
                    "stage": parsed.get("stage", function_name),
                    "duration_ms": duration_ms,
                }
            )

        total_ms = round((time.perf_counter() - chain_start) * 1000, 2)
        return {
            "run_name": run_name,
            "steps": trace,
            "final_output": json.loads(current_output),
            "total_duration_ms": total_ms,
        }

    async def run_sales_audit_chain(
        self,
        file_path: str,
        region: str = "All",
        category: str = "All",
        min_discount: float = 0.20,
        max_discount: float = 0.15,
        top_n: int = 5,
        output_dir: str = str(DEFAULT_OUTPUT_DIR),
        run_name: str = "sales_audit",
    ) -> dict:
        """Run the complete 4-step sales cleaning, filtering, bleed audit, and report chain."""
        steps = [
            {
                "plugin": "DataPlugin",
                "function": "load_and_clean_data",
                "params": {"output_dir": output_dir},
            },
            {
                "plugin": "DataPlugin",
                "function": "filter_sales_data",
                "input_arg": "data_json",
                "params": {"region": region, "category": category, "output_dir": output_dir},
            },
            {
                "plugin": "AnalysisPlugin",
                "function": "analyze_discount_bleed",
                "input_arg": "data_json",
                "params": {
                    "min_discount": min_discount,
                    "max_discount": max_discount,
                    "top_n": top_n,
                },
            },
            {
                "plugin": "ReportPlugin",
                "function": "generate_report",
                "input_arg": "analysis_json",
                "params": {"output_dir": output_dir, "run_name": run_name},
            },
        ]
        return await self.run_chain(
            steps=steps,
            initial_kwargs={"file_path": file_path},
            save_intermediates=True,
            output_dir=output_dir,
            run_name=run_name,
        )


if __name__ == "__main__":
    import asyncio

    async def _quick_smoke_run() -> None:
        wrapper = SemanticKernelServiceWrapper(enable_ai=False)
        print("Registered Semantic Kernel plugins:", wrapper.list_plugins())
        res = await wrapper.run_sales_audit_chain(
            file_path=str(BASE_DIR / "data" / "sample_regional_sales.csv"),
            output_dir=str(DEFAULT_OUTPUT_DIR),
            run_name="wrapper_smoke_test",
        )
        print("Smoke run completed in", res["total_duration_ms"], "ms ->", res["final_output"]["saved_files"])

    asyncio.run(_quick_smoke_run())
