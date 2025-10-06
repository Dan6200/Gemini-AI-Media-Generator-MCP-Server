import asyncio
import sys
import json
import random
from fastmcp import Client
from server import media_generator_mcp_server

async def exp_backoff_retry(func, *args, max_retries=5, initial_delay=1, max_delay=60, **kwargs):
    """Retries an async function with exponential backoff."""
    delay = initial_delay
    for i in range(max_retries):
        try:
            return await func(*args, **kwargs)
        except Exception as e: # Ideally, a more specific exception for 429-like errors
            if i == max_retries - 1:
                print(f"Max retries reached for {func.__name__}. Giving up.")
                raise

            # Exponential backoff with jitter
            wait = delay + random.uniform(0, delay * 0.1)
            print(f"Attempt {i + 1}/{max_retries} failed for {func.__name__}: {e}. Retrying in {wait:.2f} seconds...")
            await asyncio.sleep(wait)
            delay = min(delay * 2, max_delay)


async def generate_image(client, prompt, filepath, model_name='imagen-4', aspect_ratio='1:1', number_of_images=1):
    """Calls the generate_and_save_image tool for a single image, with retry logic."""
    print(f"Queueing 'generate_and_save_image' with prompt: '{prompt}' and filepath: '{filepath}'")
    
    tool_args = {
        "prompt": prompt,
        "filepath": filepath,
        "model_name": model_name,
        "aspect_ratio": aspect_ratio,
        "number_of_images": number_of_images
    }

    try:
        result = await exp_backoff_retry(
            client.call_tool,
            "generate_and_save_image",
            tool_args
        )
        print(f"Server response: {result}")
        return result
    except Exception as e:
        print(f"Failed to generate image for prompt '{prompt}' after multiple retries: {e}")
        return None

async def generate_images_from_list(client, images_data, model_name='imagen-4'):
    """Calls the generate_images_from_list tool on the server."""
    print("Queueing 'generate_images_from_list' with a batch of images.")

    tool_args = {
        "images_data": images_data,
        "default_model_name": model_name
    }

    try:
        # Using exp_backoff_retry for the whole batch
        results = await exp_backoff_retry(
            client.call_tool,
            "generate_images_from_list",
            tool_args
        )
        print(f"Server response for batch: {results}")
        return results
    except Exception as e:
        print(f"Failed to generate images for batch after multiple retries: {e}")
        return None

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
