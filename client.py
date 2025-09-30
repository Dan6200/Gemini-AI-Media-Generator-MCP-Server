import asyncio
import sys
import json
from fastmcp import Client
from media_generator_server import media_generator_mcp_server


async def generate_image(client, prompt, filepath, model_name='imagen-4', aspect_ratio='1:1', number_of_images=1):
    """Calls the generate_and_save_image tool for a single image."""
    print(f"Calling 'generate_and_save_image' with prompt: '{prompt}', filepath: '{filepath}', model: '{model_name}'")
    try:
        tool_args = {
            "prompt": prompt,
            "filepath": filepath,
            "model_name": model_name,
            "aspect_ratio": aspect_ratio,
            "number_of_images": number_of_images
        }
        result = await client.call_tool("generate_and_save_image", tool_args)
        print(f"Server response: {result}")
    except Exception as e:
        print(f"Error calling tool: {e}")

async def generate_images_from_list(client, images_data, model_name='imagen-4'):
    """Calls the generate_and_save_image tool for each entry in the provided list."""
    for item in images_data:
        item_model = item.get("model_name", model_name)
        item_aspect_ratio = item.get("aspect_ratio", "1:1")
        item_number_of_images = item.get("number_of_images", 1)
        
        await generate_image(
            client, 
            item["prompt"],
            item["filepath"],
            item_model,
            item_aspect_ratio,
            item_number_of_images
        )

async def main():
    """
    Connects to the MediaGeneratorServer and generates images based on command-line arguments.

    Usage:
      - From JSON file: python media_mcp_client.py <json_file_path> [default_model_name]
      - From arguments: python media_mcp_client.py "<prompt>" <filepath> [model_name] [aspect_ratio] [number_of_images]
    """
    if len(sys.argv) < 2:
        print("Usage:")
        print("  - From JSON file: python media_mcp_client.py <json_file_path> [default_model_name]")
        print("  - From arguments: python media_mcp_client.py \"<prompt>\" <filepath> [model_name] [aspect_ratio] [number_of_images]")
        return

    print("Attempting to connect to MediaGeneratorServer...")
    try:
        client = Client(media_generator_mcp_server)
    except Exception as e:
        print(f"Error connecting to MCP server: {e}")
        return

    async with client:
        print("Successfully connected to MediaGeneratorServer.")

        first_arg = sys.argv[1]

        if first_arg.endswith('.json'):
            # JSON file mode
            json_file_path = first_arg
            model = sys.argv[2] if len(sys.argv) > 2 else 'imagen-4'
            try:
                with open(json_file_path, 'r') as f:
                    images_data = json.load(f)
                await generate_images_from_list(client, images_data, model)
            except FileNotFoundError:
                print(f"Error: JSON file not found at '{json_file_path}'")
            except json.JSONDecodeError:
                print(f"Error: Could not decode JSON from '{json_file_path}'. Check file format.")
            except Exception as e:
                print(f"An unexpected error occurred: {e}")
        else:
            # Arguments mode
            if len(sys.argv) < 3:
                print("Error: For single image generation, prompt and filepath are required.")
                print("Usage: python media_mcp_client.py \"<prompt>\" <filepath> [model_name] [aspect_ratio] [number_of_images]")
                return

            prompt = sys.argv[1]
            filepath = sys.argv[2]
            model = sys.argv[3] if len(sys.argv) > 3 else 'imagen-4'
            aspect_ratio = sys.argv[4] if len(sys.argv) > 4 else '1:1'
            number_of_images = int(sys.argv[5]) if len(sys.argv) > 5 else 1
            
            await generate_image(client, prompt, filepath, model, aspect_ratio, number_of_images)

if __name__ == "__main__":
    asyncio.run(main())
