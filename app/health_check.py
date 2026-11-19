
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

services = {
    "api": "http://127.0.0.1:8000/health",
}

for service_name, url in services.items():
    try:
        with urlopen(url, timeout=3) as response:
            status_code = response.status
            body = response.read().decode("utf-8").strip()

            if status_code == 200 and body == "healthy":
                print(f"OK: {service_name} is healthy")
            elif status_code != 200:
                print(
                    f"ALERT: {service_name} returned "
                    f"HTTP {status_code}"
                )
            else:
                print(
                    f"ALERT: {service_name} returned "
                    f"unexpected body: {body!r}"
                )

    except HTTPError as error:
        print(
            f"ALERT: {service_name} returned "
            f"HTTP {error.code}"
        )
    except URLError:
        print(f"ALERT: {service_name} is unreachable")
