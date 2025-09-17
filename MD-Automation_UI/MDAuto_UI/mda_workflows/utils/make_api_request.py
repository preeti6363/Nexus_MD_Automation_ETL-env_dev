import time
import requests
import inspect
import json 

def make_api_request(url, method='GET', max_retries=3, retry_delay=2, timeout=90, **kwargs):
    """
    Send an HTTP request to the specified URL with the given HTTP method and handle retries. Returns a Response or JSON.

    Parameters:
        url (str):                   The URL to send the HTTP request to.
        method (str, optional):      The HTTP method to use for the request. Defaults to 'GET'.
        max_retries (int, optional): The maximum number of times to retry the request in case of failure. Defaults to 3.
        retry_delay (int, optional): The delay in seconds between each retry attempt. Defaults to 2 seconds.
        timeout (int, optional):     The maximum time, in seconds, to wait for the request to complete. Defaults to 30 seconds.
        **kwargs:                    Any additional keyword arguments that the `requests` library supports. 
    """

    error_logs = []
    request_methods = {
        "GET": requests.get,
        "POST": requests.post,
        "PUT": requests.put,
        "DELETE": requests.delete,
        "PATCH": requests.patch
    }

    for attempt in range(1, max_retries+1):
        try:
            # Set a request method.
            request_method = request_methods[method.upper()]
            print(f' Kwargs: {kwargs}' )
            response = request_method(url=url, timeout=timeout, **kwargs)
            # Check if request was successful. Return resposne or raise HTTPError.
            if response.ok:
                print(f'Request {attempt} to {url} was successful:\n{response.text}')
                return response
            else:
                print(f"Attempt {attempt} to {url} failed:\nLatest response:\n{response.text}")
                error_logs.append(response.text)
                response.raise_for_status()
        except requests.RequestException as e:
            print(f"Traceback for attempt {attempt}: {e}")
            if len(error_logs) < attempt-1:
                error_logs.append(str(e))
            # Wait for the next response.
            time.sleep(retry_delay) 
            if attempt >= max_retries:
                # Logs for developers.
                caller_frame = inspect.currentframe().f_back
                caller_name = caller_frame.f_code.co_name
                caller_module = inspect.getmodule(caller_frame).__name__
                # Build error content.
                error_content = {
                    "success" : False,
                    "errors": json.dumps(error_logs).encode('utf-8'),
                    "module": caller_module,
                    "method": caller_name,
                    "line": str(caller_frame)[str(caller_frame).index('line'):str(caller_frame).rfind(',')],
                }
                print("API request failed after max retries.")
                print(f"Logs for developers:\n{error_content}")
                raise Exception(error_content) 

