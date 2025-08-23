#!/usr/bin/env python3
"""
BorgDash Borgmatic Hook Script (Pure Python)

Description: Python hook script for Borgmatic to push backup status and info to BorgDash monitoring backend.
This is a drop-in replacement for the original shell script with identical functionality.

Dependencies: Only uses standard Python libraries from the approved list:
- sys: System functions and arguments  
- os: Environment variables and file operations
- json: JSON parsing and generation
- urllib.request, urllib.parse, urllib.error: HTTP requests
- subprocess: Running borgmatic commands

Project: BorgDash - Central overview of Borg backups without repository credentials or sensitive data.
Project Version: 0.1.0
Script Version: 2.0.0
Source: https://github.com/hbrennhaeuser/BorgDash
License: GNU General Public License v3.0
Copyright (C) 2025 hbrennhaeuser

Usage (identical to shell script):
    Export environment variables:
        BORGDASH_API_URL=https://your-borgdash-server.com
        BORGDASH_API_KEY=your-api-key
        BORGDASH_JOB_NAME=your-job-name
        BMC_CONFIG_PATH=/path/to/borgmatic.yaml
    
    Call from borgmatic hooks:
        before_everything:
            - /path/to/borgmatic_hook.py type:before event:action when:create
        after_create:
            - /path/to/borgmatic_hook.py type:after event:action when:create state:finish
            - /path/to/borgmatic_hook.py type:after event:action when:create state:fail
        after_everything:
            - /path/to/borgmatic_hook.py type:after event:everything when:

Error Handling: 
    - Script NEVER exits with non-zero code (borgmatic requirement)
    - All errors are logged to stderr but don't break borgmatic execution
    - Comprehensive exception handling for all operations
"""

import sys
import os
import json
import urllib.request
import urllib.parse
import urllib.error
import subprocess


class BorgDashHook:
    """BorgDash hook handler for Borgmatic"""
    
    def __init__(self):
        # Environment variables
        self.api_url = os.environ.get('BORGDASH_API_URL')
        self.api_key = os.environ.get('BORGDASH_API_KEY')
        self.job_name = os.environ.get('BORGDASH_JOB_NAME')
        self.config_path = os.environ.get('BMC_CONFIG_PATH')
        
        # Hook parameters
        self.hook_type = None
        self.event = None
        self.when = None
        self.state = None
        
    def log(self, message):
        """Log message to stderr"""
        print(f"[BorgDashHook]{message}", file=sys.stderr)
        
    def validate_environment(self):
        """Validate required environment variables"""
        missing = []
        if not self.api_url:
            missing.append('BORGDASH_API_URL')
        if not self.api_key:
            missing.append('BORGDASH_API_KEY')
        if not self.job_name:
            missing.append('BORGDASH_JOB_NAME')
        if not self.config_path:
            missing.append('BMC_CONFIG_PATH')
            
        if missing:
            self.log(f"Missing required environment variables: {', '.join(missing)}")
            return False
            
        if not self.config_path or not os.path.isfile(self.config_path):
            self.log(f"Borgmatic configuration file not found: '{self.config_path}'")
            return False
            
        return True
        
    def parse_arguments(self, args):
        """Parse borgmatic hook arguments in key:value format"""
        hook_args = {}
        
        for arg in args:
            # Handle key:'value' with potential escaped quotes
            if ':' in arg:
                key, value = arg.split(':', 1)
                # Remove quotes if present
                if value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                    # Handle escaped quotes
                    value = value.replace("\\'", "'")
                hook_args[key] = value
            else:
                self.log(f"Invalid argument format: {arg}")
                
        # Extract parameters
        self.hook_type = hook_args.get('type', '')  # before, after
        self.event = hook_args.get('event', '')     # everything, action
        self.when = hook_args.get('when', '')       # create, purge, etc.
        self.state = hook_args.get('state', '')     # finish, fail
        
    def validate_parameters(self):
        """Validate mandatory hook parameters"""
        if not self.hook_type or not self.event:
            self.log("Mandatory parameters missing: type (before, after) and event (everything, action) are required")
            return False
        return True
        
    def make_api_request(self, endpoint, payload, timeout=60):
        """Make API request to BorgDash backend"""
        if not self.api_url:
            return False, 0, "API URL not configured"
            
        if not self.api_key:
            return False, 0, "API key not configured"
            
        try:
            url = self.api_url.rstrip('/') + endpoint
            
            # Prepare request
            req = urllib.request.Request(url)
            req.add_header('Content-Type', 'application/json')
            req.add_header('Authorization', f'Bearer {self.api_key}')
            
            # Convert payload to JSON bytes
            if isinstance(payload, dict):
                data = json.dumps(payload).encode('utf-8')
            else:
                data = payload.encode('utf-8')
            
            # Make request
            with urllib.request.urlopen(req, data=data, timeout=timeout) as response:
                status_code = response.getcode()
                response_body = response.read().decode('utf-8')
                
                # Parse JSON response
                try:
                    json_response = json.loads(response_body)
                    if json_response.get('status') == 'success':
                        return True, status_code, 'Success'
                    else:
                        error_msg = json_response.get('message', 'Unknown API error')
                        return False, status_code, error_msg
                except json.JSONDecodeError:
                    return False, status_code, f'Invalid JSON response: {response_body}'
                    
        except urllib.error.HTTPError as e:
            try:
                error_body = e.read().decode('utf-8')
                error_json = json.loads(error_body)
                error_msg = error_json.get('message', f'HTTP {e.code}: {e.reason}')
            except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
                error_msg = f'HTTP {e.code}: {e.reason}'
            return False, e.code, error_msg
            
        except urllib.error.URLError as e:
            return False, 0, f'URL Error: {str(e.reason)}'
            
        except (OSError, IOError, ConnectionError) as e:
            return False, 0, f'Request failed: {str(e)}'
            
    def run_borgmatic_command(self, command, timeout=120):
        """Run borgmatic command and return JSON output"""
        if not self.config_path:
            self.log("Borgmatic config path not set")
            return None
            
        cmd = ['borgmatic', '-c', self.config_path] + command + ['--json']
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=True
            )
            return json.loads(result.stdout)
        except subprocess.TimeoutExpired:
            self.log(f"Borgmatic command timed out: {' '.join(cmd)}")
            return None
        except subprocess.CalledProcessError as e:
            self.log(f"Borgmatic command failed: {e}")
            return None
        except json.JSONDecodeError as e:
            self.log(f"Failed to parse borgmatic JSON output: {e}")
            return None
        except (OSError, IOError, FileNotFoundError) as e:
            self.log(f"Error running borgmatic command: {e}")
            return None
            
    def submit_borgmatic_rinfo(self):
        """Submit borgmatic rinfo to API"""
        try:
            self.log("Querying borgmatic rinfo")
            
            rinfo_data = self.run_borgmatic_command(['rinfo'])
            if rinfo_data is None:
                self.log("Failed to run borgmatic rinfo command")
                return False
                
            payload = {
                'job_id': self.job_name,
                'rinfo_data': rinfo_data
            }
            
            self.log("Pushing rinfo to BorgDash-API")
            success, status_code, message = self.make_api_request('/api/v1/push/borgmatic/rinfo', payload, 60)
            
            if success:
                self.log("Successfully submitted borgmatic rinfo")
                return True
            else:
                self.log(f"Failed to submit borgmatic rinfo (HTTP {status_code}): {message}")
                return False
        except (TypeError, ValueError, KeyError) as e:
            self.log(f"Error preparing rinfo data: {e}")
            return False
            
    def submit_borgmatic_info(self):
        """Submit borgmatic info to API"""
        try:
            self.log("Querying borgmatic info")
            
            info_data = self.run_borgmatic_command(['info'])
            if info_data is None:
                self.log("Failed to run borgmatic info command")
                return False
                
            payload = {
                'job_id': self.job_name,
                'info_data': info_data
            }
            
            self.log("Pushing info to BorgDash-API")
            success, status_code, message = self.make_api_request('/api/v1/push/borgmatic/info', payload, 60)
            
            if success:
                self.log("Successfully submitted borgmatic info")
                return True
            else:
                self.log(f"Failed to submit borgmatic info (HTTP {status_code}): {message}")
                return False
        except (TypeError, ValueError, KeyError) as e:
            self.log(f"Error preparing info data: {e}")
            return False
            
    def push_event(self, event_type, message, info_content=None, action=None):
        """Push event to API"""
        try:
            payload = {
                'job_id': self.job_name,
                'type': event_type,
                'message': message
            }
            
            if action:
                payload['extra'] = {'action': action}
                
            if info_content:
                payload['info'] = info_content
                
            success, status_code, response_message = self.make_api_request('/api/v1/push/event', payload, 10)
            
            if success:
                self.log(f"Successfully pushed {event_type} event (action: {action})")
            else:
                self.log(f"Failed to push {event_type} event (HTTP {status_code}): {response_message}")
        except (TypeError, ValueError, KeyError) as e:
            self.log(f"Error preparing event data: {e}")
            
    def before_create(self):
        """Hook: before everything"""
        self.log(f"Starting backup operations for job: {self.job_name}")
        self.push_event("start", "Backup operations started", action="create")
        
    def after_create(self):
        """Hook: after everything"""
        self.log(f"Completed backup operations for job: {self.job_name}")
        self.push_event("stop", "Backup operations completed", action="create")
        
    def after_create_finish(self):
        """Hook: after create finish (success)"""
        self.log(f"Archive creation completed successfully for job: {self.job_name}")
        self.push_event("success", "Archive creation completed successfully", action="create")
        
    def after_create_fail(self):
        """Hook: after create fail (error)"""
        self.log(f"Archive creation failed for job: {self.job_name}")
        self.push_event("failed", "Archive creation failed", action="create")
        
    def execute_hook(self):
        """Execute appropriate hook based on parameters"""
        hook_name = f"{self.hook_type}_{self.event}_{self.when}"
        
        if hook_name == "before_action_create":
            self.before_create()
        elif hook_name == "after_action_create":
            # Handle create hooks based on state
            if self.state == "finish":
                self.after_create_finish()
            elif self.state == "fail":
                self.after_create_fail()
            else:
                self.log(f"No specific handler for after_create with state={self.state}")
            self.after_create()
        elif hook_name == "after_everything_":
            self.submit_borgmatic_rinfo()
            self.submit_borgmatic_info()
        else:
            self.log(f"No specific handler for hook: '{hook_name}'")
            
    def run(self, args):
        """Main execution method with comprehensive error handling"""
        try:
            # Validate environment
            if not self.validate_environment():
                return 0  # Always exit successfully as per requirements
                
            # Parse arguments
            self.parse_arguments(args)
            
            # Validate parameters
            if not self.validate_parameters():
                return 0  # Always exit successfully as per requirements
                
            # Execute hook
            self.execute_hook()
            
        except KeyboardInterrupt:
            self.log("Script interrupted by user")
        except (OSError, IOError) as e:
            self.log(f"System error: {e}")
        except (TypeError, ValueError, AttributeError) as e:
            self.log(f"Data error: {e}")
        
        return 0  # Always exit successfully


def main():
    """Main entry point with guaranteed zero exit code"""
    try:
        hook = BorgDashHook()
        exit_code = hook.run(sys.argv[1:])
        sys.exit(exit_code)
    except (KeyboardInterrupt, EOFError):
        # Handle user interruptions gracefully
        print("[BorgDashHook]Script interrupted", file=sys.stderr)
        sys.exit(0)
    except (OSError, IOError, MemoryError) as e:
        # Handle system-level errors
        print(f"[BorgDashHook]System error: {e}", file=sys.stderr)
        sys.exit(0)
    except (TypeError, ValueError, AttributeError, ImportError) as e:
        # Handle code/data errors
        print(f"[BorgDashHook]Runtime error: {e}", file=sys.stderr)
        sys.exit(0)


if __name__ == '__main__':
    main()
