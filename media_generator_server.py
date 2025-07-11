import os
import base64
import datetime
import json
from fastmcp import FastMCP
from typing import Dict, Any

# --- Configuration ---
# Directory where generated images will be saved.
# This directory will be created if it does not exist.
GENERATED_IMAGES_DIR = "generated_images"

# --- Initialize MCP Server ---
# Create an MCP server instance with a descriptive name.
# This name will be visible to MCP clients.
mcp = FastMCP("MediaGeneratorServer")

# --- Helper Function for API Call ---
async def call_media_api(prompt: str, model_name: str) -> Dict[str, Any]:
    """
    Makes an HTTP call to the media generation API.

    Args:
        prompt (str): The text prompt for image generation.
        model_name (str): The name of the model to use (e.g., "imagen-3", "imagen-4", "veo-2").

    Returns:
        Dict[str, Any]: A dictionary containing the API response,
                        including base64 encoded image data if successful.
    """
    # Retrieve the API key from the environment variable.
    apiKey = os.getenv("GEMINI_API_KEY")
    if not apiKey:
        print("Error: GEMINI_API_KEY environment variable not set.")
        return {"error": "GEMINI_API_KEY environment variable not set."}

    # Dynamically set the API URL based on the model name
    if model_name == "imagen-3":
        apiUrl = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key={apiKey}"
    elif model_name == "imagen-4":
        apiUrl = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-4.0-generate-preview-06-06:predict?key={apiKey}"
    elif model_name == "imagen-4-ultra":
        apiUrl = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-4.0-ultra-generate-preview-06-06:predict?key={apiKey}"
    elif model_name == "veo-2":
        apiUrl = f"https://generativelanguage.googleapis.com/v1beta/models/veo-2.0-generate-001:predict?key={apiKey}"
    else:
        return {"error": f"Unsupported model name: {model_name}"}

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }

    print(f"Making API call with prompt: '{prompt}' using model: {model_name}")

    try:
        import requests
        headers = {'Content-Type': 'application/json'}
        response = requests.post(apiUrl, headers=headers, data=json.dumps(payload))
        response.raise_for_status() # Raise an exception for HTTP errors (4xx or 5xx)
        return response.json()
    except ImportError:
        print("Warning: 'requests' library not found. Cannot make actual API calls.")
        print("Please install it: pip install requests")
        # Fallback to a mock response for demonstration if requests is not available
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "Mock response: Image generation not available without 'requests' library."}
                        ]
                    }
                }
            ]
        }
    except requests.exceptions.RequestException as e:
        print(f"Error making media API call: {e}")
        return {"error": str(e)}
    except Exception as e:
        print(f"An unexpected error occurred during API call: {e}")
        return {"error": str(e)}


@mcp.tool()
async def generate_and_save_image(prompt: str, filename: str = None, model_name: str = "imagen-4") -> str:
    """
    Generates an image using a generic model and saves it to the filesystem.

    Args:
        prompt (str): The text prompt to guide the image generation.
        filename (str, optional): The desired filename for the image (e.g., "my_image.png").
                                  If not provided, a timestamped filename will be used.
        model_name (str, optional): The name of the model to use (e.g., "imagen-3", "imagen-4", "imagen-4-ultra", "veo-3").
                                    Defaults to "imagen-4".

    Returns:
        str: The absolute path to the saved image file, or an error message.
    """
    try:
        # Ensure the output directory exists
        os.makedirs(GENERATED_IMAGES_DIR, exist_ok=True)

        # Generate a unique filename if not provided
        if not filename:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"image_{timestamp}.png"
        elif not filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            # Ensure a common image extension if provided without one
            filename = f"{filename}.png"

        file_path = os.path.join(GENERATED_IMAGES_DIR, filename)

        print(f"Attempting to generate image for prompt: '{prompt}' using model: {model_name}")
        media_response = await call_media_api(prompt, model_name)

        if "candidates" in media_response and len(media_response["candidates"]) > 0:
            # Assuming the response contains text that can be converted to an image or a direct image
            # For now, let's assume it's a text response and we'll just save a placeholder or log it.
            # In a real scenario, you'd parse the image data from the response.
            response_text = media_response["candidates"][0]["content"]["parts"][0]["text"]
            if "bytesBase64Encoded" in response_text: # This is a placeholder for actual image data
                base64_image = response_text.split("bytesBase64Encoded\": \"")[1].split("\"")[0]
                image_data = base64.b64decode(base64_image)
                with open(file_path, "wb") as f:
                    f.write(image_data)
                absolute_path = os.path.abspath(file_path)
                print(f"Image saved successfully to: {absolute_path}")
                return f"Image generated and saved to: {absolute_path}"
            else:
                # If no image data, just return the text response or log it.
                print(f"Received text response: {response_text}")
                return f"Image generation requested, but received text response: {response_text}. No image saved."
        elif "error" in media_response:
            return f"Error from media API: {media_response['error']}"
        else:
            return "Error: Unexpected response structure from media API."

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return f"An error occurred during image generation or saving: {e}"

# --- Main execution block for running the server ---
if __name__ == "__main__":
    print(f"MCP Server '{mcp.name}' starting...")
    print(f"Images will be saved in the '{GENERATED_IMAGES_DIR}' directory.")
    print("To stop the server, press Ctrl+C.")
    try:
        # Run the server using standard I/O.
        # This allows tools like Claude Desktop to connect to it.
        mcp.run()
    except KeyboardInterrupt:
        print("\nMCP Server stopped by user (Ctrl+C).")
    except Exception as e:
        print(f"Error starting or running MCP server: {e}")
        import traceback
        traceback.print_exc()

