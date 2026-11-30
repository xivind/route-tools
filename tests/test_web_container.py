"""The container files: the Dockerfile, the run script, the health check and the log config."""
import configparser
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class ContainerFilesTests(unittest.TestCase):
    def test_log_config_is_console_only(self):
        config = configparser.ConfigParser()
        config.read(REPO / "src/web/uvicorn_log_config.ini")
        self.assertEqual(config["handlers"]["keys"], "consoleHandler")

    def test_dockerfile_runs_app_with_healthcheck(self):
        text = (REPO / "DOCKERFILE").read_text()
        for needle in ["FROM python:3.12-slim", "uv sync --locked --no-dev", "web.main:app",
                       "HEALTHCHECK", "web/healthcheck.py", "EXPOSE 8000"]:
            self.assertIn(needle, text)

    def test_create_script_has_no_personal_paths_and_uses_env_file(self):
        text = (REPO / "create-container-route-tools.sh").read_text()
        self.assertIn("--env-file", text)
        self.assertIn("HOST_PORT=8001", text)
        self.assertNotIn("/home/", text)
        self.assertTrue(os.access(REPO / "create-container-route-tools.sh", os.X_OK))

    def test_healthcheck_reports_unreachable_server(self):
        result = subprocess.run([sys.executable, str(REPO / "src/web/healthcheck.py")],
                                capture_output=True, text=True,
                                env={**os.environ, "HEALTH_URL": "http://127.0.0.1:9/health"})
        self.assertEqual(result.returncode, 1)

    def test_readme_documents_web_app_strava_and_docker(self):
        text = (REPO / "README.md").read_text()
        for heading in ["## Web app", "## Strava API app", "## Docker"]:
            self.assertIn(heading, text)
        self.assertIn("create-container-route-tools.sh", text)
        self.assertIn("Authorization Callback Domain", text)
        self.assertIn("python src\\generate-wheel.py", text)


if __name__ == "__main__":
    unittest.main()
