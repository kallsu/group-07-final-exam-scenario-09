"""Packaging contracts, plus opt-in checks of the actual running acceptance stack.

Run with STACK_TEST_RUNTIME=1 and COMPOSE_FILE pointing to the acceptance files
and COMPOSE_PROJECT_NAME=iot-lesson-11-acceptance for container checks.
Docker-dependent checks skip explicitly when Docker access is unavailable.
"""
import json
import os
from pathlib import Path
import subprocess
import unittest
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


class StackContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compose = ["docker", "compose", "-f", str(ROOT / "compose.yaml")]
        if os.getenv("STACK_TEST_RUNTIME") == "1":
            cls.compose = ["docker", "compose"]
        try:
            result = subprocess.run(cls.compose + ["config", "--format", "json"],
                                    capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise unittest.SkipTest(f"Docker Compose unavailable: {exc}")
        if result.returncode:
            raise unittest.SkipTest(f"Docker Compose unavailable: {result.stderr.strip()}")
        cls.config = json.loads(result.stdout)
        cls.services = cls.config["services"]

    def test_acyclic_startup_and_registration_independent_health(self):
        active, done = set(), set()
        def visit(name):
            self.assertNotIn(name, active, f"Startup cycle at {name}")
            if name in done:
                return
            active.add(name)
            for dependency in self.services[name].get("depends_on", {}):
                visit(dependency)
            active.remove(name)
            done.add(name)
        for name in self.services:
            visit(name)
        self.assertEqual(set(self.services["backend"]["depends_on"]), {"postgres", "public-broker"})
        for name in ("backend", "gateway"):
            health = " ".join(self.services[name]["healthcheck"]["test"])
            self.assertNotIn("registrations", health)
            self.assertNotIn("activation", health)

    def test_s09_api_is_available_to_the_frontend(self):
        service = self.services["s09-api"]
        self.assertEqual(service["build"]["dockerfile"], "backend-api/Dockerfile")
        self.assertEqual(service["command"][:2], ["uvicorn", "s09.api:app"])
        self.assertEqual(service["environment"]["DATABASE_URL"],
                         self.services["backend"]["environment"]["DATABASE_URL"])
        self.assertEqual(service["environment"]["S09_MQTT_HOST"], "public-broker")
        self.assertIn("8001/api/health", " ".join(service["healthcheck"]["test"]))
        self.assertEqual(service["environment"]["S09_ENABLE_FAULT_INJECTION"], "false")
        self.assertEqual(self.services["frontend"]["depends_on"]["s09-api"]["condition"],
                         "service_healthy")
        self.assertIn("set $s09_api s09-api:8001;", (ROOT / "frontend-web/nginx.conf").read_text())

    def test_s09_external_overlay_uses_one_public_broker_and_run_id(self):
        environment = os.environ.copy()
        environment["S09_RUN_ID"] = "contract-run-01"
        command = [
            "docker", "compose",
            "-f", str(ROOT / "compose.yaml"),
            "-f", str(ROOT / "compose.s09.external.yaml"),
            "config", "--format", "json",
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30, env=environment)
        self.assertEqual(result.returncode, 0, result.stderr)
        services = json.loads(result.stdout)["services"]
        for name in ("s09-api", "s09-ingestion", "s09-simulator"):
            with self.subTest(service=name):
                settings = services[name]["environment"]
                self.assertEqual(settings["S09_MQTT_HOST"], "test.mosquitto.org")
                self.assertEqual(settings["S09_MQTT_PORT"], "1883")
                self.assertEqual(settings["S09_RUN_ID"], "contract-run-01")

    def test_network_boundaries_and_build_context(self):
        backend = self.services["backend"]
        self.assertEqual(Path(backend["build"]["context"]).resolve(), ROOT)
        self.assertEqual(backend["build"]["dockerfile"], "backend-api/Dockerfile")
        self.assertEqual(backend["environment"]["PUBLIC_MQTT_HOST"], "public-broker")
        for name in ("sensors", "actuators"):
            self.assertEqual(self.services[name]["environment"]["MQTT_HOST"], "gateway")
            self.assertEqual(self.services[name]["environment"]["ENVIRONMENT_URL"], "http://environment:8081")
        for name in ("gateway", "actuators"):
            self.assertEqual(self.services[name]["environment"]["BACKEND_API_URL"], "http://backend:8000")
        self.assertNotIn("ports", self.services["gateway"])
        self.assertEqual(self.services["actuators"]["command"], ["python", "-m", "actuators.main"])
        if os.getenv("STACK_TEST_RUNTIME") != "1":
            self.assertEqual(self.config["name"], "lesson11")
            self.assertNotIn("ports", self.services["postgres"])
            self.assertEqual(self.services["gateway"]["image"], "iot-lesson-11-simulator:local")
            for name, port in (("public-broker", 11883), ("backend", 18000), ("frontend", 18080)):
                self.assertEqual(self.services[name]["ports"][0]["host_ip"], "127.0.0.1")
                self.assertEqual(int(self.services[name]["ports"][0]["published"]), port)
        self.assertNotIn("lesson-09", json.dumps(self.config))
        self.assertNotIn("lesson10", json.dumps(self.config))
        self.assertNotIn("lesson-10", json.dumps(self.config))

    def test_s09_frontend_upstreams_are_compose_services(self):
        nginx = (ROOT / "frontend-web/nginx.conf").read_text()
        self.assertIn("resolver 127.0.0.11 valid=10s ipv6=off;", nginx)
        self.assertIn("set $backend backend:8000;", nginx)
        self.assertIn("set $s09_api s09-api:8001;", nginx)
        self.assertIn("proxy_pass http://$backend;", nginx)
        self.assertIn("proxy_pass http://$s09_api;", nginx)
        for service in ("backend", "s09-api"):
            self.assertIn(service, self.services)

        s09_api = self.services["s09-api"]
        self.assertEqual(s09_api["command"][:2], ["uvicorn", "s09.api:app"])
        self.assertEqual(s09_api["environment"]["S09_MQTT_HOST"], "public-broker")
        self.assertIn("postgres", s09_api["depends_on"])
        self.assertIn("public-broker", s09_api["depends_on"])

        simulator = self.services["s09-simulator"]
        self.assertEqual(simulator["command"], ["python", "-m", "s09.simulator"])
        self.assertEqual(simulator["environment"]["S09_MQTT_HOST"], "public-broker")
        self.assertEqual(
            s09_api["environment"]["S09_RUN_ID"],
            simulator["environment"]["S09_RUN_ID"],
        )

        ingestion = self.services["s09-ingestion"]
        self.assertEqual(ingestion["command"], ["python", "-m", "s09.ingestion"])
        self.assertEqual(ingestion["environment"]["S09_MQTT_HOST"], "public-broker")
        self.assertEqual(
            s09_api["environment"]["S09_RUN_ID"],
            ingestion["environment"]["S09_RUN_ID"],
        )
        self.assertIn("postgres", ingestion["depends_on"])
        self.assertIn("public-broker", ingestion["depends_on"])

    def test_protected_sql_and_safe_server_logging_are_packaged(self):
        dockerfile = (ROOT / "backend-api/Dockerfile").read_text()
        self.assertIn("COPY database/personal_access.sql ./database/personal_access.sql", dockerfile)
        self.assertIn("COPY database/s09.sql ./database/s09.sql", dockerfile)
        self.assertIn("COPY s09 ./s09", dockerfile)
        self.assertTrue(
            any(
                volume.get("source") == str(ROOT / "database/s09.sql")
                and volume.get("target") == "/docker-entrypoint-initdb.d/02-s09.sql"
                and volume.get("read_only")
                for volume in self.services["postgres"]["volumes"]
            )
        )
        self.assertIn('"--no-access-log"', dockerfile)
        nginx = (ROOT / "frontend-web/nginx.conf").read_text()
        self.assertIn("access_log off;", nginx)
        self.assertIn("error_log /dev/null crit;", nginx)

    @unittest.skipUnless(os.getenv("STACK_TEST_RUNTIME") == "1", "Opt in with STACK_TEST_RUNTIME=1")
    def test_actual_images_import_shared_modules_and_find_upgrade_sql(self):
        scripts = {
            "backend": "from app.data.registration_repository import RegistrationRepository; import app.data.actuator_mqtt; import configurations.device_registry,mqtt_connection; from s09.repository import S09Repository; from s09.service import S09Service; from pathlib import Path; assert all(Path('/app/database/' + name).is_file() for name in ('registration.sql', 'personal_access.sql', 's09.sql'))",
            "s09-api": "import s09.api",
            "s09-simulator": "import s09.simulator",
            "s09-ingestion": "import s09.ingestion",
            "gateway": "import gateway.main,registration_client,configurations.room_layout,mqtt_connection",
            "environment": "import environment.main,configurations.room_layout",
            "sensors": "import sensors.main,configurations.device_registry",
            "actuators": "import actuators.main,actuators.environment_delivery,registration_client,configurations.room_layout",
        }
        for service, script in scripts.items():
            with self.subTest(service=service):
                result = subprocess.run(self.compose + ["exec", "-T", service, "python", "-B", "-c", script],
                                        capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipUnless(os.getenv("STACK_TEST_RUNTIME") == "1", "Opt in with STACK_TEST_RUNTIME=1")
    def test_actual_stack_health_and_packaged_frontend(self):
        result = subprocess.run(self.compose + ["ps", "--format", "json"],
                                capture_output=True, text=True, timeout=30, check=True)
        try:
            rows = json.loads(result.stdout)
        except json.JSONDecodeError:
            rows = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        if isinstance(rows, dict):
            rows = [rows]
        self.assertEqual({r["Service"] for r in rows}, set(self.services))
        for row in rows:
            self.assertEqual(row["State"], "running", row)
            if row["Service"] in ("postgres", "backend", "s09-api", "gateway", "environment", "public-broker"):
                self.assertEqual(row["Health"], "healthy", row)
        base = os.getenv("STACK_FRONTEND_URL", "http://127.0.0.1:18080")
        for path in ("/api/v1/health", "/api/health", "/s09.html", "/scripts/registration.js",
                     "/scripts/actuators.js", "/scripts/personal-access.js", "/scripts/s09.js"):
            with urlopen(base + path, timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.read())


if __name__ == "__main__":
    unittest.main()
