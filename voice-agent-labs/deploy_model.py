"""Deploy a voice model in your Foundry project, or reuse one that's already there."""

import argparse

import voice_lab

DEPLOYMENT_TYPES = ("GlobalStandard", "DataZoneStandard")


def plan(models: list[dict], usage: list[dict], name: str, wanted: int) -> tuple[dict, str, int]:
    """Pick the deployment type that comes closest to the capacity you asked for."""
    versions = [item for item in models if item["name"] == name]
    if not versions:
        raise SystemExit(f"Your project's region doesn't offer {name}.")
    model = next((item for item in versions if item["isDefaultVersion"]), versions[0])
    left = {item["name"]["value"]: int(item["limit"] - item["currentValue"]) for item in usage}
    capacity = dict.fromkeys(DEPLOYMENT_TYPES, 0)
    for sku in model["skus"]:
        capacity[sku["name"]] = min(wanted, left.get(sku["usageName"], 0))
    kind = max(DEPLOYMENT_TYPES, key=capacity.get)
    if capacity[kind] < 1:
        raise SystemExit(f"Your subscription has no {name} quota left. Ask for more, then retry.")
    return model, kind, capacity[kind]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="For example, gpt-realtime-2.1 or gpt-live-1.2.")
    parser.add_argument("--capacity", type=int, default=5, help="Quota to use, if available.")
    args = parser.parse_args()

    project = voice_lab.project_id()
    account = ("--resource-group", project["group"], "--name", project["account"])
    deployments = voice_lab.az("cognitiveservices", "account", "deployment", "list", *account)
    ready = next(
        (
            item for item in deployments
            if item["properties"]["model"]["name"] == args.model
            and item["properties"]["provisioningState"] == "Succeeded"
        ),
        None,
    )
    if ready is None:
        location = voice_lab.az("cognitiveservices", "account", "show", *account)["location"]
        model, kind, capacity = plan(
            voice_lab.az("cognitiveservices", "account", "list-models", *account),
            voice_lab.az("cognitiveservices", "usage", "list", "--location", location),
            args.model, args.capacity,
        )
        print(f"Deploying {args.model} as {kind} with a capacity of {capacity}.")
        ready = voice_lab.az(
            "cognitiveservices", "account", "deployment", "create", *account,
            "--deployment-name", args.model, "--model-name", args.model,
            "--model-version", model["version"], "--model-format", model["format"],
            "--sku-name", kind, "--sku-capacity", str(capacity),
        )

    live = args.model.startswith("gpt-live")
    voice_lab.save_setting("GPT_LIVE_DEPLOYMENT" if live else "REALTIME_DEPLOYMENT", ready["name"])
    print(f"Ready: {ready['name']} ({ready['sku']['name']}, capacity {ready['sku']['capacity']})")


if __name__ == "__main__":
    main()
