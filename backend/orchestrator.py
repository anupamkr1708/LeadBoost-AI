from typing import List, Dict, Callable
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

from scraper import scrape_company
from validator import validate_email
from enrich import enrich_company_data
from scorer import score_lead


class LeadOrchestrator:
    """
    Orchestrates the full lead intelligence pipeline with:
    - Explicit lifecycle states
    - Per-step timing & status
    - Partial failure tolerance
    - Deterministic execution
    """

    PIPELINE_STEPS = [
        ("scrape", scrape_company),
        ("validate", validate_email),
        ("enrich", enrich_company_data),
        ("score", score_lead),
    ]

    def __init__(self, max_workers: int = 5):
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def process_bulk(self, urls: List[str]) -> List[Dict]:
        """
        Process multiple URLs through the full pipeline.
        Always returns structured output per URL.
        """

        contexts = await self._initialize_contexts(urls)

        for step_name, step_fn in self.PIPELINE_STEPS:
            await self._run_step_parallel(contexts, step_name, step_fn)

        # Stable sorting by score
        contexts.sort(key=lambda ctx: ctx["data"].get("score", 0), reverse=True)

        return [ctx["data"] for ctx in contexts]

    def process_single(self, url: str) -> Dict:
        """
        Synchronous single-lead processing.
        Useful for debugging & interviews.
        """
        context = self._init_context(url)

        for step_name, step_fn in self.PIPELINE_STEPS:
            self._run_step_sync(context, step_name, step_fn)

        return context["data"]

    # ------------------------------------------------------------------
    # CONTEXT INITIALIZATION
    # ------------------------------------------------------------------

    async def _initialize_contexts(self, urls: List[str]) -> List[Dict]:
        loop = asyncio.get_running_loop()

        tasks = [
            loop.run_in_executor(self.executor, self._init_context, url) for url in urls
        ]

        return await asyncio.gather(*tasks)

    def _init_context(self, url: str) -> Dict:
        return {
            "data": {"website": url},
            "lifecycle": "initialized",
            "step_status": {},
            "errors": {},
            "metrics": {},
        }

    # ------------------------------------------------------------------
    # PIPELINE EXECUTION
    # ------------------------------------------------------------------

    async def _run_step_parallel(
        self, contexts: List[Dict], step_name: str, step_fn: Callable
    ) -> None:

        loop = asyncio.get_running_loop()

        tasks = [
            loop.run_in_executor(
                self.executor, self._run_step_sync, ctx, step_name, step_fn
            )
            for ctx in contexts
        ]

        await asyncio.gather(*tasks)

    def _run_step_sync(self, context: Dict, step_name: str, step_fn: Callable) -> None:
        """
        Executes a single pipeline step safely.
        Mutates context in-place.
        """

        start_time = time.time()

        try:
            input_data = context["data"]

            # Run step
            output_data = step_fn(input_data)

            if not isinstance(output_data, dict):
                raise ValueError("Pipeline step must return a dict")

            context["data"].update(output_data)
            context["step_status"][step_name] = "success"
            context["lifecycle"] = "in_progress"

        except Exception as e:
            # Step-level failure should NOT kill entire pipeline
            context["errors"][step_name] = str(e)
            context["step_status"][step_name] = "failed"

        finally:
            elapsed_ms = int((time.time() - start_time) * 1000)
            context["metrics"][f"{step_name}_ms"] = elapsed_ms

    # ------------------------------------------------------------------
    # CLEANUP
    # ------------------------------------------------------------------

    def close(self):
        self.executor.shutdown(wait=True)
