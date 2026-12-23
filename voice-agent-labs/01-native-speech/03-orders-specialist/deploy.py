"""Build the orders MCP server in Azure, start it, and connect it to your Foundry project."""

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
SOURCE = FOLDER / "orders-mcp"


def image_tag() -> str:
    """Name the image after what's in it, so unchanged code never restarts the server."""
    files = ("Dockerfile", "requirements.txt", "server.py")
    return hashlib.sha256(b"".join((SOURCE / name).read_bytes() for name in files)).hexdigest()[:12]


def main() -> None:
    lab_id = voice_lab.lab_id()
    project = voice_lab.project_id()
    inventory = voice_lab.az(
        "containerapp", "show", "--resource-group", project["group"],
        "--name", voice_lab.setting("SERVICE_INVENTORYMCP_RESOURCE_NAME"),
    )
    registry = inventory["properties"]["configuration"]["registries"][0]
    registry_name = registry["server"].split(".")[0]
    image = f"orders-mcp-{lab_id}:{image_tag()}"
    voice_lab.save_setting("ORDERS_REGISTRY", registry_name)  # Clean-up looks here.

    print(f"Building {image} in Azure. This takes a minute or two.")
    voice_lab.az(
        "acr", "build", "--registry", registry_name,
        "--image", image, "--no-logs", str(SOURCE),
    )

    print(f"Starting mcp-orders-{lab_id} and connecting it to your project.")
    parameters = {
        "labId": lab_id,
        "image": f"{registry['server']}/{image}",
        "location": inventory["location"],
        "environmentId": inventory["properties"]["managedEnvironmentId"],
        "registryServer": registry["server"],
        "registryIdentityId": registry["identity"],
        "inventoryAppName": inventory["name"],
        "accountName": project["account"],
        "projectName": project["project"],
        "audience": voice_lab.setting("INVENTORY_MCP_AUDIENCE"),
    }
    # The first round adds the sign-in while the server is private. The second one opens it.
    for public in ("false", "true"):
        deployment = voice_lab.az(
            "deployment", "group", "create", "--resource-group", project["group"],
            "--name", f"orders-mcp-{lab_id}", "--template-file", str(FOLDER / "orders.bicep"),
            "--parameters", *(f"{name}={value}" for name, value in parameters.items()),
            f"public={public}",
        )
    outputs = deployment["properties"]["outputs"]
    connection = outputs["connectionName"]["value"]
    voice_lab.save_setting("ORDERS_CONNECTION", connection)
    print(f"Server:     {outputs['url']['value']}")
    print(f"Connection: {connection}")


if __name__ == "__main__":
    main()
