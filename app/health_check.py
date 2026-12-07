import json
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from app.incidents import create_incident


def check_service(service_name, url):
    try:
        with urlopen(url, timeout=3) as response:
            status_code = response.status
            body = json.loads(response.read().decode("utf-8"))

            if status_code == 200 and body.get("status") == "healthy":
                return {
                    "service": service_name,
                    "status": "healthy",
                    "http_status": status_code,
                }

            return {
                "service": service_name,
                "status": "unhealthy",
                "http_status": status_code,
            }

    except HTTPError as error:
        return {
            "service": service_name,
            "status": "unhealthy",
            "http_status": error.code,
        }

    except URLError:
        return {
            "service": service_name,
            "status": "unreachable",
            "http_status": None,
        }

def main():
    services = {
        "api": "http://127.0.0.1:8000/health",
        "worker": "http://127.0.0.1:8001/health",
    }

    healthy_count = 0
    unhealthy_count = 0
    unreachable_count = 0

    for service_name, url in services.items():
        result = check_service(service_name, url)

        if result["status"] == "healthy":
            healthy_count += 1
            print(f"OK: {service_name} is healthy")

        else:
            incident = create_incident(
                service_name=service_name,
                status=result["status"],
                http_status=result["http_status"],
            )

            print(f"INCIDENT: {incident}")

            if result["status"] == "unreachable":
                unreachable_count += 1
                print(f"ALERT: {service_name} is unreachable")
            else:
                unhealthy_count += 1
                print(f"ALERT: {service_name} is unhealthy")

    print()
    print("Health Check Summary")
    print(f"Healthy services: {healthy_count}")
    print(f"Unhealthy services: {unhealthy_count}")
    print(f"Unreachable services: {unreachable_count}")


if __name__ == "__main__":
    main()
