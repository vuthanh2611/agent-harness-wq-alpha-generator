import os
import time
import webbrowser
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

from dotenv import load_dotenv
import requests

from constants import (
    ALPHAS_ENDPOINT,
    BASE_URL,
    AUTH_ENDPOINT,
    DEFAULT_TIMEOUT,
    SIMULATIONS_ENDPOINT,
)


class BrainAPIError(Exception):
    pass


class BrainAuthenticationError(BrainAPIError):
    pass


class BrainSimulationError(BrainAPIError):
    pass


class BrainAPIClient:
    def __init__(
        self,
        auto_open_browser: bool = True,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        load_dotenv()
        self.base_url = BASE_URL
        self.auto_open_browser = auto_open_browser
        self.timeout = timeout
        self.session = requests.Session()
        self._load_credentials()

    def _load_credentials(self) -> None:
        email = os.environ.get("BRAIN_EMAIL")
        password = os.environ.get("BRAIN_PASSWORD")
        if not email or not password:
            raise ValueError(
                "Missing BRAIN_EMAIL or BRAIN_PASSWORD in environment variables.\n"
                "Please set them in your .env file in the project root."
            )
        self.session.auth = (email, password)

    def _full_url(self, path_or_url: str) -> str:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            return path_or_url
        return urljoin(f"{self.base_url}/", path_or_url.lstrip("/"))

    def _safe_json(self, response: requests.Response) -> Any:
        try:
            return response.json()
        except Exception:
            return response.text

    def _request(
        self,
        method: str,
        path_or_url: str,
        expected_status: int | tuple[int, ...] | list[int] | None = None,
        **kwargs: Any,
    ) -> requests.Response:
        url = self._full_url(path_or_url)
        response = self.session.request(method, url, timeout=self.timeout, **kwargs)

        if expected_status is not None:
            if isinstance(expected_status, int):
                allowed = {expected_status}
            else:
                allowed = set(expected_status)

            if response.status_code not in allowed:
                raise BrainAPIError(
                    f"{method.upper()} {url} failed with status "
                    f"{response.status_code}: {self._safe_json(response)}"
                )

        return response

    def authenticate(
        self,
        expiry: int | None = None,
        recaptcha: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if expiry is not None:
            payload["expiry"] = expiry
        if recaptcha is not None:
            payload["recaptcha"] = recaptcha

        response = self.session.post(
            self._full_url(AUTH_ENDPOINT),
            json=payload if payload else None,
            timeout=self.timeout,
        )

        if response.status_code == 204:
            return {"authenticated": True, "status_code": response.status_code}

        if response.status_code in (200, 201):
            return response.json()

        if response.status_code == 401:
            auth_type = response.headers.get("WWW-Authenticate")
            location = response.headers.get("Location")
            auth_body = self._safe_json(response)

            if auth_type == "persona" or location or (
                isinstance(auth_body, dict) and "inquiry" in auth_body
            ):
                return self._handle_biometrics(response, auth_body)

            raise BrainAuthenticationError(
                f"Authentication failed: {self._safe_json(response)}"
            )

        raise BrainAuthenticationError(
            "Authentication failed with unexpected status "
            f"{response.status_code}: {self._safe_json(response)}"
        )

    def _handle_biometrics(
        self,
        auth_response: requests.Response,
        auth_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        auth_url = self._full_url(AUTH_ENDPOINT).rstrip("/")
        persona_endpoint = f"{auth_url}/persona"

        location = auth_response.headers.get("Location")

        if location:
            if location.startswith("http://") or location.startswith("https://"):
                verify_url = location
            elif location.startswith("/"):
                verify_url = urljoin(self.base_url, location)
            else:
                verify_url = f"{auth_url}/{location}"
        else:
            inquiry = auth_body.get("inquiry") if isinstance(auth_body, dict) else None
            if not inquiry:
                raise BrainAuthenticationError(
                    f"Biometric auth required but no inquiry found: {auth_body}"
                )
            verify_url = f"{persona_endpoint}?inquiry={inquiry}"

        print("Biometric authentication required.")
        print(f"Open this URL in your browser:\n{verify_url}")

        if self.auto_open_browser:
            webbrowser.open(verify_url)

        input("Press Enter after completing biometric verification... ")

        inquiry_from_url = parse_qs(urlparse(verify_url).query).get(
            "inquiry", [None]
        )[0]

        if isinstance(auth_body, dict) and auth_body:
            follow_payload = auth_body
        elif inquiry_from_url:
            follow_payload = {"inquiry": inquiry_from_url}
        else:
            follow_payload = None

        # Important: post to /authentication/persona, not the full browser URL
        follow_up = self.session.post(
            persona_endpoint,
            json=follow_payload,
            timeout=self.timeout,
        )

        print("Biometric follow-up status:", follow_up.status_code)
        print("Biometric follow-up body:", self._safe_json(follow_up))

        if follow_up.status_code in (200, 201):
            try:
                return follow_up.json()
            except Exception:
                return {"status_code": follow_up.status_code, "text": follow_up.text}

        # Sometimes auth may already be valid even if the callback response is weird
        auth_check = self.session.get(auth_url, timeout=self.timeout)
        print("Auth check status:", auth_check.status_code)
        print("Auth check body:", self._safe_json(auth_check))

        if auth_check.status_code == 200:
            return auth_check.json()

        if auth_check.status_code == 204:
            print(
                "Biometric verification accepted. Waiting 5 seconds "
                "for session activation..."
            )
            time.sleep(5)
            return {"authenticated": True, "status_code": auth_check.status_code}

        raise BrainAuthenticationError(
            f"Biometric follow-up failed: {follow_up.status_code} "
            f"{self._safe_json(follow_up)}; auth check failed: "
            f"{auth_check.status_code} {self._safe_json(auth_check)}"
        )

    def _get_json_with_retry(
        self,
        endpoint: str,
        context: str,
        verbose: bool = True,
        max_retries: int = 1,
        max_wait_seconds: float = 60,
    ) -> dict[str, Any]:
        retries = 0
        total_wait = 0.0

        while True:
            response = self._request("GET", endpoint, expected_status=200)
            retry_after = response.headers.get("Retry-After")

            if retry_after not in (None, "", "0", 0):
                delay = float(retry_after)

                if retries >= max_retries:
                    raise BrainAPIError(
                        f"{context}: exceeded max retries ({max_retries})"
                    )

                if total_wait + delay > max_wait_seconds:
                    raise BrainAPIError(
                        f"{context}: exceeded max wait time "
                        f"({max_wait_seconds} seconds)"
                    )

                retries += 1
                total_wait += delay

                if verbose:
                    print(
                        f"{context} not ready. Sleeping {delay} seconds... "
                        f"(retry {retries}/{max_retries}, "
                        f"total wait: {total_wait:.1f}s)"
                    )

                time.sleep(delay)
                continue

            return response.json()

    def auth_status(self) -> dict[str, Any] | None:
        response = self._request("GET", AUTH_ENDPOINT)

        if response.status_code == 204:
            return None
        if response.status_code == 200:
            return response.json()

        raise BrainAuthenticationError(
            f"Unexpected auth status response: {response.status_code}"
        )

    def logout(self) -> None:
        self._request("DELETE", AUTH_ENDPOINT, expected_status=(200, 204))

    def simulation_options(self) -> dict[str, Any]:
        response = self._request("OPTIONS", SIMULATIONS_ENDPOINT, expected_status=200)
        return response.json()

    def create_simulation(
        self,
        simulation_data: dict[str, Any] | list[dict[str, Any]],
    ) -> str:
        response = self._request(
            "POST",
            SIMULATIONS_ENDPOINT,
            json=simulation_data,
            expected_status=201,
        )

        location = response.headers.get("Location")
        if not location:
            raise BrainSimulationError(
                "Simulation created but no Location header returned."
            )

        return self._full_url(location)

    def get_simulation(self, simulation_id_or_url: str) -> dict[str, Any]:
        response = self._request("GET", simulation_id_or_url, expected_status=200)
        return response.json()

    def wait_for_simulation(
        self,
        simulation_id_or_url: str,
        verbose: bool = True,
    ) -> dict[str, Any]:
        url = self._full_url(simulation_id_or_url)

        while True:
            response = self._request("GET", url, expected_status=200)
            retry_after = response.headers.get("Retry-After")

            if retry_after not in (None, "", "0", 0):
                delay = float(retry_after)
                if verbose:
                    print(f"Simulation still running. Sleeping {delay} seconds...")
                time.sleep(delay)
                continue

            data = response.json()
            status = data.get("status")

            if status in {"ERROR", "FAIL", "TIMEOUT", "CANCELLED"}:
                raise BrainSimulationError(
                    f"Simulation ended with status={status}: {data}"
                )

            return data

    def get_alpha(self, alpha_id: str) -> dict[str, Any]:
        response = self._request(
            "GET",
            f"{ALPHAS_ENDPOINT}/{alpha_id}",
            expected_status=200,
        )
        return response.json()

    def list_recordsets(self, alpha_id: str, verbose: bool = True) -> dict[str, Any]:
        return self._get_json_with_retry(
            f"{ALPHAS_ENDPOINT}/{alpha_id}/recordsets",
            "list_recordsets",
            verbose=verbose,
        )

    def get_recordset(
        self,
        alpha_id: str,
        recordset_name: str,
        verbose: bool = True,
    ) -> dict[str, Any]:
        return self._get_json_with_retry(
            f"{ALPHAS_ENDPOINT}/{alpha_id}/recordsets/{recordset_name}",
            f"get_recordset({recordset_name})",
            verbose=verbose,
        )

    def get_diversity(
        self,
        user_id: str,
        grouping: str = "region,delay,dataCategory",
    ) -> dict[str, Any]:
        response = self._request(
            "GET",
            f"/users/{user_id}/activities/diversity",
            params={"grouping": grouping},
            expected_status=200,
        )
        return response.json()

    @staticmethod
    def recordset_to_rows(recordset: dict[str, Any]) -> list[dict[str, Any]]:
        schema = recordset.get("schema", {})
        properties = schema.get("properties", [])
        records = recordset.get("records", [])

        columns = [prop["name"] for prop in properties]
        return [dict(zip(columns, record)) for record in records]

    def simulate_regular_alpha(
        self,
        expression: str,
        instrument_type: str = "EQUITY",
        region: str = "USA",
        universe: str = "TOP3000",
        delay: int = 1,
        decay: int = 15,
        neutralization: str = "SUBINDUSTRY",
        truncation: float = 0.08,
        max_trade: str = "ON",
        pasteurization: str = "ON",
        test_period: str = "P1Y6M",
        unit_handling: str = "VERIFY",
        nan_handling: str = "OFF",
        language: str = "FASTEXPR",
        visualization: bool = False,
        verbose: bool = True,
    ) -> dict[str, Any]:
        simulation_data = {
            "type": "REGULAR",
            "settings": {
                "instrumentType": instrument_type,
                "region": region,
                "universe": universe,
                "delay": delay,
                "decay": decay,
                "neutralization": neutralization,
                "truncation": truncation,
                "maxTrade": max_trade,
                "pasteurization": pasteurization,
                "testPeriod": test_period,
                "unitHandling": unit_handling,
                "nanHandling": nan_handling,
                "language": language,
                "visualization": visualization,
            },
            "regular": expression,
        }

        simulation_url = self.create_simulation(simulation_data)
        simulation_result = self.wait_for_simulation(simulation_url, verbose=verbose)

        alpha_id = simulation_result.get("alpha")
        if not alpha_id:
            raise BrainSimulationError(
                f"Simulation completed but no alpha id returned: {simulation_result}"
            )

        alpha = self.get_alpha(alpha_id)

        return {
            "simulation": simulation_result,
            "alpha": alpha,
        }


def main() -> None:
    client = BrainAPIClient()

    try:
        auth_info = client.authenticate()
        print("Authenticated successfully")
        print(auth_info)

        status = client.auth_status()
        print("Current auth status:")
        print(status)

        # # Simple simulation test
        # result = client.simulate_regular_alpha("close", verbose=True)
        # alpha_id = result["alpha"]["id"]
        # print("Alpha ID:", alpha_id)

        # # List available recordsets
        # recordsets = client.list_recordsets(alpha_id)
        # print("Available recordsets:")
        # print(recordsets)

        # # Get pnl recordset
        # pnl = client.get_recordset(alpha_id, "pnl")
        # rows = client.recordset_to_rows(pnl)
        # print("First 5 pnl rows:")
        # print(rows[:5])

    except Exception as e:
        print("Test failed:", e)


if __name__ == "__main__":
    main()
