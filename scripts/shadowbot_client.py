import requests
import json
import sys
import argparse
import os
import uuid

# Configuration path within the skill directory for persistence
CONFIG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(CONFIG_DIR, ".shadowbot_config.json")

class ShadowBotClient:
    def __init__(self, access_key_id=None, access_key_secret=None, base_url="https://api.yingdao.com"):
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.base_url = base_url
        self.token = None

        if not self.access_key_id or not self.access_key_secret:
            self.load_config()

    def load_config(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r") as f:
                    config = json.load(f)
                    self.access_key_id = config.get("accessKeyId")
                    self.access_key_secret = config.get("accessKeySecret")
                    return True
            except Exception:
                pass
        return False

    def save_config(self, access_key_id, access_key_secret):
        config = {
            "accessKeyId": access_key_id,
            "accessKeySecret": access_key_secret
        }
        with open(CONFIG_PATH, "w") as f:
            json.dump(config, f, indent=2)
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret

    def get_token(self):
        if not self.access_key_id or not self.access_key_secret:
            raise Exception("AK/SK not configured. Please provide them or run save_config.")
        
        url = f"{self.base_url}/oapi/token/v2/token/create"
        params = {
            "accessKeyId": self.access_key_id,
            "accessKeySecret": self.access_key_secret
        }
        response = requests.get(url, params=params)
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                self.token = result["data"]["accessToken"]
                return self.token
            else:
                raise Exception(f"Auth failed: {result.get('msg')}")
        raise Exception(f"Failed to connect to API: {response.status_code}")

    def _get_headers(self):
        if not self.token:
            self.get_token()
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    # --- Atomic Capabilities ---

    def list_apps(self, app_name=None, page=1, size=20):
        """Discover applications by name or list all."""
        url = f"{self.base_url}/oapi/app/open/query/list"
        data = {"page": str(page), "size": str(size)}
        if app_name:
            data["appName"] = app_name
        response = requests.post(url, headers=self._get_headers(), json=data)
        return response.json()

    def get_app_params(self, robot_uuid):
        """Query the parameter structure of a specific app."""
        url = f"{self.base_url}/oapi/robot/v2/queryRobotParam"
        params = {"robotUuid": robot_uuid}
        response = requests.get(url, headers=self._get_headers(), params=params)
        return response.json()

    def list_robots(self, status=None, key=None, page=1, size=20):
        """Monitor robots and check availability (e.g., status='idle')."""
        url = f"{self.base_url}/oapi/dispatch/v2/client/list"
        data = {"page": str(page), "size": str(size)}
        if status: data["status"] = status
        if key: data["key"] = key
        response = requests.post(url, headers=self._get_headers(), json=data)
        return response.json()

    def start_job(self, robot_uuid, account_name=None, robot_client_group_uuid=None, params=None, priority="middle"):
        """Execute a single application (Job)."""
        url = f"{self.base_url}/oapi/dispatch/v2/job/start"
        data = {
            "robotUuid": robot_uuid,
            "priority": priority,
            "idempotentUuid": str(uuid.uuid4())
        }
        if account_name: data["accountName"] = account_name
        if robot_client_group_uuid: data["robotClientGroupUuid"] = robot_client_group_uuid
        if params: data["params"] = params
        response = requests.post(url, headers=self._get_headers(), json=data)
        return response.json()

    def stop_job(self, job_uuid):
        """Stop a running job."""
        url = f"{self.base_url}/oapi/dispatch/v2/job/stop"
        data = {"jobUuid": job_uuid}
        response = requests.post(url, headers=self._get_headers(), json=data)
        return response.json()

    def query_job_result(self, job_uuid):
        """Query the execution result of a job."""
        url = f"{self.base_url}/oapi/dispatch/v2/job/query"
        params = {"jobUuid": job_uuid}
        response = requests.get(url, headers=self._get_headers(), params=params)
        return response.json()

    def query_log(self, job_uuid):
        """Fetch logs for a job (Polling mode)."""
        url = f"{self.base_url}/oapi/dispatch/v2/job/log/query"
        params = {"jobUuid": job_uuid}
        response = requests.get(url, headers=self._get_headers(), params=params)
        return response.json()

    def list_schedules(self, page=1, size=20):
        """List predefined tasks/schedules."""
        url = f"{self.base_url}/oapi/dispatch/v2/schedule/list"
        data = {"page": str(page), "size": str(size)}
        response = requests.post(url, headers=self._get_headers(), json=data)
        return response.json()

    def start_task(self, schedule_uuid, schedule_rela_params=None):
        """Execute a predefined task (Task)."""
        url = f"{self.base_url}/oapi/dispatch/v2/task/start"
        data = {
            "scheduleUuid": schedule_uuid,
            "idempotentUuid": str(uuid.uuid4()),
            "scheduleRelaParams": schedule_rela_params or []
        }
        response = requests.post(url, headers=self._get_headers(), json=data)
        return response.json()

    def upload_file(self, file_path):
        """Upload a file to ShadowBot."""
        url = f"{self.base_url}/oapi/dispatch/v2/file/upload"
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(url, headers=self._get_headers(), files=files)
        return response.json()

def main():
    parser = argparse.ArgumentParser(description="ShadowBot RPA Atomic Client")
    parser.add_argument("--action", required=True, choices=[
        "save_config", "load_config", "list_apps", "get_app_params", 
        "list_robots", "start_job", "stop_job", "query_job", 
        "query_log", "list_schedules", "start_task", "upload_file"
    ])
    parser.add_argument("--ak", help="Access Key ID")
    parser.add_argument("--sk", help="Access Key Secret")
    parser.add_argument("--app_name", help="Filter apps by name")
    parser.add_argument("--robot_uuid", help="Target robotUuid (App ID)")
    parser.add_argument("--account_name", help="Account name for execution")
    parser.add_argument("--robot_client_group_uuid", help="Robot client group UUID")
    parser.add_argument("--job_uuid", help="Target jobUuid")
    parser.add_argument("--task_uuid", help="Target taskUuid")
    parser.add_argument("--schedule_uuid", help="Target scheduleUuid")
    parser.add_argument("--status", help="Filter robots by status (idle, busy, offline)")
    parser.add_argument("--params", help="JSON string for application params")
    parser.add_argument("--file_path", help="Local file path for upload")
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--size", type=int, default=20)

    args = parser.parse_args()
    client = ShadowBotClient(args.ak, args.sk)

    try:
        if args.action == "save_config":
            if not args.ak or not args.sk:
                raise Exception("--ak and --sk are required for save_config")
            client.save_config(args.ak, args.sk)
            print(json.dumps({"success": True, "message": "Config saved successfully"}))
        
        elif args.action == "load_config":
            if client.load_config():
                print(json.dumps({"success": True, "ak": client.access_key_id}))
            else:
                print(json.dumps({"success": False, "message": "No config found"}))

        elif args.action == "list_apps":
            print(json.dumps(client.list_apps(args.app_name, args.page, args.size), indent=2, ensure_ascii=False))

        elif args.action == "get_app_params":
            print(json.dumps(client.get_app_params(args.robot_uuid), indent=2, ensure_ascii=False))

        elif args.action == "list_robots":
            print(json.dumps(client.list_robots(args.status, page=args.page, size=args.size), indent=2, ensure_ascii=False))

        elif args.action == "start_job":
            p = json.loads(args.params) if args.params else None
            print(json.dumps(client.start_job(args.robot_uuid, account_name=args.account_name, robot_client_group_uuid=args.robot_client_group_uuid, params=p), indent=2, ensure_ascii=False))

        elif args.action == "stop_job":
            print(json.dumps(client.stop_job(args.job_uuid), indent=2, ensure_ascii=False))

        elif args.action == "query_job":
            print(json.dumps(client.query_job_result(args.job_uuid), indent=2, ensure_ascii=False))

        elif args.action == "query_log":
            print(json.dumps(client.query_log(args.job_uuid), indent=2, ensure_ascii=False))

        elif args.action == "list_schedules":
            print(json.dumps(client.list_schedules(args.page, args.size), indent=2, ensure_ascii=False))

        elif args.action == "start_task":
            p = json.loads(args.params) if args.params else None
            print(json.dumps(client.start_task(args.schedule_uuid, schedule_rela_params=p), indent=2, ensure_ascii=False))

        elif args.action == "upload_file":
            print(json.dumps(client.upload_file(args.file_path), indent=2, ensure_ascii=False))

    except Exception as e:
        print(json.dumps({"success": False, "error": str(e)}), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
