import argparse
import logging
import sys

from langgraph.graph import StateGraph, END

from ai_detector_and_humanizer.state import SystemGraphState
from ai_detector_and_humanizer.nodes.initialize import initialize_and_tokenize_node
from ai_detector_and_humanizer.nodes.detector1 import detector_1_node
from ai_detector_and_humanizer.nodes.humanizer import surgical_humanizer_node
from ai_detector_and_humanizer.nodes.compile import compile_output_node
from ai_detector_and_humanizer.router import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger(__name__)


def build_pipeline() -> StateGraph:
    builder = StateGraph(SystemGraphState)

    builder.add_node("initialize_and_tokenize_node", initialize_and_tokenize_node)
    builder.add_node("detector_1_node", detector_1_node)
    builder.add_node("surgical_humanizer_node", surgical_humanizer_node)
    builder.add_node("compile_output_node", compile_output_node)

    builder.set_entry_point("initialize_and_tokenize_node")
    builder.add_edge("initialize_and_tokenize_node", "detector_1_node")

    builder.add_conditional_edges("detector_1_node", router)

    builder.add_edge("surgical_humanizer_node", "detector_1_node")
    builder.add_edge("compile_output_node", END)

    return builder.compile()


def run_pipeline(text: str) -> SystemGraphState:
    graph = build_pipeline()
    initial: SystemGraphState = {
        "raw_input": text,
        "sentences": [],
        "loop_count": 0,
        "final_output": "",
    }
    result = graph.invoke(initial)
    return result


def main_cli() -> None:
    parser = argparse.ArgumentParser(
        description="AI Detector & Humanizer — Single-Detector Adversarial Loop"
    )
    parser.add_argument(
        "input",
        nargs="?",
        default=None,
        help="Text to humanize (reads from stdin if not provided)",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable debug logging"
    )
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    if args.input:
        text = args.input
    else:
        text = sys.stdin.read().strip()

    if not text:
        logger.error("No input text provided.")
        sys.exit(1)

    logger.info("=" * 60)
    logger.info("Starting AI Detector & Humanizer Pipeline")
    logger.info("=" * 60)
    print(text, file=sys.stderr)

    result = run_pipeline(text)

    logger.info("=" * 60)
    logger.info("Pipeline finished — %d loop(s) executed", result.get("loop_count", 0))
    logger.info("=" * 60)

    print("\n" + result.get("final_output", ""))


if __name__ == "__main__":
    main_cli()
