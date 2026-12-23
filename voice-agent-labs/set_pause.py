"""Change how long a caller can pause before the agent starts to answer."""

import argparse

import voice_lab


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", help="Which agent to change: native, prompt, or hosted.")
    parser.add_argument("milliseconds", type=int, help="Silence that ends the caller's turn.")
    args = parser.parse_args()

    agent_name = voice_lab.agent_name(args.agent)
    with voice_lab.project() as project:
        definition = voice_lab.latest(project, agent_name)
        definition.audio.input.turn_detection.silence_duration_ms = args.milliseconds
        voice_lab.save(project, agent_name, definition)


if __name__ == "__main__":
    main()
