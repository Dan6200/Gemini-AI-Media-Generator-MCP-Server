import asyncio
import sys
from fastmcp import Client
from server import media_generator_mcp_server


import json

client = None
try:
    print("Attempting to connect to MediaGeneratorServer...")
    client = Client(media_generator_mcp_server)
    print("Successfully connected to MediaGeneratorServer.")
except Exception as e:
    print(f"Error connecting to or interacting with MCP server: {e}")

async def generate_images_from_list(client, images_data, model_name='imagen-4'):
    """
    Calls the generate_and_save_image tool for each entry in the provided list.
    """
    for item in images_data:
        result = await client.call_tool("generate_and_save_image", {"prompt": item["prompt"], "filepath": item["filepath"], "model": item["model_name"] or model_name})
        print(f"Server response: {result}")

async def main():
    """
    Connects to the ImagenImageGeneratorServer and calls the generate_images_from_list tool
    for each entry in the JSON file.
    """
    if not client:
        return
    
    if len(sys.argv) < 2:
        print("Usage: python generate_images_from_json.py <json_file_path> [model_name]")
        return

    json_file_path = sys.argv[1]
    model=sys.argv[2]

    async with client:
        print("Pinging the server...")
        await client.ping()
        try:
            with open(json_file_path, 'r') as f:
                images_data = json.load(f)
            await generate_images_from_list(client, images_data,model)
        except FileNotFoundError:
            print(f"Error: JSON file not found at '{json_file_path}'")
        except json.JSONDecodeError:
            print(f"Error: Could not decode JSON from '{json_file_path}'. Check file format.")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")


if __name__ == "__main__":
    asyncio.run(main())

