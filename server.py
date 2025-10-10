import os
import datetime
import asyncio
import random
from typing import Any, Dict, List
from fastmcp import FastMCP

from google import genai
from google.genai.types import GenerateImagesConfig

# --- Configuration ---
# Directory where generated images will be saved by default.
# This directory will be created if it does not exist.
GENERATED_IMAGES_DIR = "generated_images"

# Use new, more descriptive environment variable names
GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT")
GOOGLE_CLOUD_LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1") # Default location

# --- Initialize MCP Server ---
# Create an MCP server instance with a descriptive name.
# This name will be visible to MCP clients.
media_generator_mcp_server = FastMCP("MediaGeneratorServer")

# --- Helper Function for API Call ---
async def call_media_api(prompt: str, filepath: str|None, model_name: str, aspect_ratio: str|None, number_of_images: int|None) -> str:
    """
    Makes an HTTP call to the media generation API using ADC for authentication.

    Args:
        prompt (str): The text prompt for media generation.
        model_name (str): The name of the model to use.
        aspect_ratio (str): The aspect ratio of the generated image (e.g., "1:1", "16:9").
        number_of_images (int): The number of images to generate (1-4).

    Returns:
        Dict[str, Any]: A dictionary containing the API response,
                        including base64 encoded media data if successful.
    """

    mediaClient = genai.Client()
    model:str|None = None
    image=None

    # Dynamically set the API URL based on the model name
    if model_name == "imagen-3":
        model = "imagen-3.0-generate-002"
    elif model_name == "imagen-4":
        model = "imagen-4.0-generate-001"
    elif model_name == "imagen-4-ultra":
        model = "imagen-4.0-ultra-generate-001"
    elif model_name == "veo-2":
        model = "veo-2.0-generate-001"
    else:
        raise Exception(f"Unsupported model name: {model_name}")

    print(f"Creating image with prompt: '{prompt}' using model: {model_name}")

    if model_name.startswith("imagen"):
        image = mediaClient.models.generate_images(
            model=model,
            prompt=prompt,
            config=GenerateImagesConfig(aspect_ratio=aspect_ratio,number_of_images=number_of_images)
            )


    # Generate a unique filename if not provided
    if not filepath:
        directory = os.path.dirname(GENERATED_IMAGES_DIR)
        os.makedirs(directory, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"image_{timestamp}.png"
        filepath = os.path.join(directory, filename)

    if image and image.generated_images and image.generated_images[0].image:
        image.generated_images[0].image.save(filepath)

    print("Image Created")
    return filepath


@media_generator_mcp_server.tool()
async def generate_and_save_image(
    prompt: str,
    filepath: str | None = None,
    model_name: str = "imagen-4",
    aspect_ratio: str|None = "1:1",
    number_of_images: int|None = 1
) -> str:
    """
    Generates an image using a generic model and saves it to the filesystem.

    Args:
        prompt (str): The text prompt to guide the image generation.
        filepath (str, optional): The filepath to save the image to.
                                          Defaults to GENERATED_IMAGES_DIR/[timestampted_random_filename].png if not specified.
        model_name (str, optional): The name of the model to use (e.g., "imagen-4", "imagen-4-ultra").
                                    Defaults to "imagen-4".
        aspect_ratio (str, optional): The aspect ratio for the generated images.
                                      Supported values: "1:1", "3:4", "4:3", "9:16", "16:9".
                                      Defaults to "1:1".
        number_of_images (int, optional): The number of images to generate, from 1 to 4.
                                          Defaults to 1.

    Returns:
        str: The absolute path to the saved image file, or an error message.
    """
    try:

        print(f"Attempting to generate image for prompt: '{prompt}' using model: {model_name}")
        imagepath = await call_media_api(
            prompt,
            filepath, model_name,
            aspect_ratio=aspect_ratio,
            number_of_images=number_of_images
        )

        return imagepath

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return f"An error occurred during image generation or saving: {e}"


@media_generator_mcp_server.tool()
async def generate_images_from_list(
    images_data: List[Dict[str, Any]],
    default_model_name: str = "imagen-4",
) -> List[str]:
    """
    Generates multiple images from a list of prompts and saves them to the filesystem.

    Args:
        images_data (List[Dict[str, Any]]): A list of dictionaries, where each dictionary
                                            contains the parameters for a single image generation.
                                            Required keys: "prompt".
                                            Optional keys: "filepath", "model_name", "aspect_ratio", "number_of_images".
        default_model_name (str, optional): The default model to use if not specified in an item.
                                            Defaults to "imagen-4".

    Returns:
        List[str]: A list of absolute paths to the saved image files.
    """
    filepaths = []
    for item in images_data:
        prompt = item.get("prompt")
        if not prompt:
            print("Skipping item due to missing 'prompt'.")
            continue

        filepath = item.get("filepath")  # Can be None

        # Use item-specific model or the default, then fallback to the function's default
        model_name = item.get("model_name", default_model_name)
        aspect_ratio = item.get("aspect_ratio", "1:1")
        number_of_images = item.get("number_of_images", 1)

        try:
            print(
                f"Attempting to generate image for prompt: '{prompt}' using model: {model_name}"
            )
            imagepath = await call_media_api(
                prompt,
                filepath,
                model_name,
                aspect_ratio=aspect_ratio,
                number_of_images=number_of_images,
            )
            filepaths.append(imagepath)
        except Exception as e:
            error_message = (
                f"An error occurred during image generation for prompt: '{prompt}': {e}"
            )
            print(error_message)
            filepaths.append(error_message)

    return filepaths


# --- Main execution block for running the server ---
if __name__ == "__main__":
    print(f"MCP Server '{media_generator_mcp_server.name}' starting...")
    print(f"Images will be saved in the '{GENERATED_IMAGES_DIR}' directory.")
    print("To stop the server, press Ctrl+C.")
    try:
        # Run the server using standard I/O.
        # This allows tools like Claude Desktop to connect to it.
        media_generator_mcp_server.run()
    except KeyboardInterrupt:
        print("\nMCP Server stopped by user (Ctrl+C).")
    except Exception as e:
        print(f"Error starting or running MCP server: {e}")
        import traceback
        traceback.print_exc()
