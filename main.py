import httpx
from flask import Request, Response
from functions_framework import http
import gzip
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get target URL from environment
TARGET_URL = os.getenv("TARGET_URL", "https://jsonplaceholder.typicode.com")

# Headers to exclude from forwarding
EXCLUDED_HEADERS = {
    "host",
    "connection",
    "content-length",
    "transfer-encoding",
    "keep-alive",
    "content-encoding",  # Let httpx handle decompression
    "accept-encoding",  # Control what encoding we request
}

@http
def proxy(request: Request) -> Response:
    """
    HTTP Cloud Function that proxies requests to jsonplaceholder.typicode.com
    Forwards all request methods and filters sensitive headers
    """
    try:
        # Extract the path from the request URL (everything after the domain)
        full_path = request.path.lstrip("/")
        
        # Construct target URL using environment variable
        target_url = f"{TARGET_URL}/{full_path}"
        
        # Preserve query parameters
        if request.query_string:
            target_url += f"?{request.query_string.decode('utf-8')}"
        
        # Forward headers (exclude sensitive ones)
        headers = {
            key: value
            for key, value in request.headers.items()
            if key.lower() not in EXCLUDED_HEADERS
        }
        # Request uncompressed responses to avoid gzip issues
        headers["Accept-Encoding"] = "identity"
        
        # Make the upstream request
        with httpx.Client() as client:
            upstream_response = client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=request.get_data(),
                cookies=request.cookies,
            )
        
        # Filter response headers
        response_headers = {
            name: value
            for name, value in upstream_response.headers.items()
            if name.lower() not in EXCLUDED_HEADERS
        }
        
        return Response(
            response=upstream_response.content,
            status=upstream_response.status_code,
            headers=response_headers,
            mimetype=upstream_response.headers.get("content-type"),
        )
    
    except Exception as e:
        return Response(
            response=f"Proxy error: {str(e)}",
            status=500,
        )