import asyncio
from fastmcp import Client

async def main():
    """
    Connects to the ImagenImageGeneratorServer and calls the generate_and_save_image tool.
    """
    client = None
    try:
        print("Attempting to connect to ImagenImageGeneratorServer...")
        client = await Client.connect("ImagenImageGeneratorServer")
        print("Successfully connected to ImagenImageGeneratorServer.")

        prompt = "A futuristic city at sunset with flying cars"
        filename = "test_image.png"

        print(f"Calling 'generate_and_save_image' with prompt: '{prompt}' and filename: '{filename}'")
        result = await client.call("generate_and_save_image", prompt=prompt, filename=filename)
        print(f"Server response: {result}")

    except Exception as e:
        print(f"Error connecting to or interacting with MCP server: {e}")
    finally:
        if client:
            print("Closing client connection.")
            await client.close()

if __name__ == "__main__":
    asyncio.run(main())

