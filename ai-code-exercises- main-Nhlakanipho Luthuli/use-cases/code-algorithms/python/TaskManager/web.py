#!/usr/bin/env python3
"""
Task Manager Web Server
Provides a web interface for the Task Manager application.
"""

import json
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import mimetypes

from task_manager import TaskManager


# Global TaskManager instance to persist data across requests
task_manager_instance = TaskManager()


class TaskManagerHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    @property
    def task_manager(self):
        return task_manager_instance

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # Set CORS headers
        self.send_cors_headers()

        if path == '/' or path == '/index.html':
            self.serve_file('index.html', 'text/html')
        elif path.startswith('/api/tasks'):
            self.handle_api_get(path, parsed_path.query)
        elif path == '/api/stats':
            self.handle_stats()
        else:
            self.send_json_error(404, "File not found")

    def do_POST(self):
        self.send_cors_headers()

        if self.path == '/api/tasks':
            self.handle_create_task()
        else:
            self.send_json_error(404, "Endpoint not found")

    def do_PUT(self):
        self.send_cors_headers()

        if self.path.startswith('/api/tasks/'):
            path_parts = self.path.split('/')
            if len(path_parts) >= 4:
                task_id = path_parts[3]
                if len(path_parts) == 5 and path_parts[4] == 'status':
                    self.handle_update_status(task_id)
                elif len(path_parts) == 5 and path_parts[4] == 'priority':
                    self.handle_update_priority(task_id)
                else:
                    self.handle_update_task(task_id)
        else:
            self.send_json_error(404, "Endpoint not found")

    def do_DELETE(self):
        self.send_cors_headers()

        if self.path.startswith('/api/tasks/'):
            path_parts = self.path.split('/')
            if len(path_parts) == 4:
                task_id = path_parts[3]
                self.handle_delete_task(task_id)
        else:
            self.send_json_error(404, "Endpoint not found")

    def do_OPTIONS(self):
        self.send_cors_headers()
        self.end_headers()

    def send_cors_headers(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def serve_file(self, filename, content_type):
        try:
            with open(filename, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_json_error(404, "File not found")

    def handle_api_get(self, path, query):
        if path == '/api/tasks':
            params = parse_qs(query)
            status_filter = params.get('status', [None])[0]
            priority_filter = params.get('priority', [None])[0]
            overdue_filter = params.get('overdue', [False])[0] == 'true'

            if priority_filter:
                priority_filter = int(priority_filter)

            tasks = self.task_manager.list_tasks(status_filter, priority_filter, overdue_filter)
            self.send_json_response([self.task_to_dict(task) for task in tasks])
        elif path.startswith('/api/tasks/'):
            task_id = path.split('/')[-1]
            task = self.task_manager.get_task_details(task_id)
            if task:
                self.send_json_response(self.task_to_dict(task))
            else:
                self.send_json_error(404, "Task not found")

    def handle_stats(self):
        stats = self.task_manager.get_statistics()
        self.send_json_response(stats)

    def handle_create_task(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            tags = data.get('tags', [])
            task_id = self.task_manager.create_task(
                data['title'],
                data.get('description', ''),
                data.get('priority', 2),
                data.get('due_date'),
                tags
            )

            if task_id:
                self.send_json_response({'id': task_id, 'message': 'Task created successfully'})
            else:
                self.send_json_error(400, "Failed to create task")
        except Exception as e:
            self.send_json_error(400, f"Invalid request: {str(e)}")

    def handle_update_task(self, task_id):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            # Update task fields
            task = self.task_manager.storage.get_task(task_id)
            if not task:
                self.send_json_error(404, "Task not found")
                return

            if 'title' in data:
                task.title = data['title']
            if 'description' in data:
                task.description = data['description']
            if 'priority' in data:
                from models import TaskPriority
                task.priority = TaskPriority(data['priority'])
            if 'due_date' in data:
                if data['due_date']:
                    task.due_date = datetime.strptime(data['due_date'], '%Y-%m-%d')
                else:
                    task.due_date = None
            if 'tags' in data:
                task.tags = data['tags']

            task.updated_at = datetime.now()
            self.task_manager.storage.save()

            self.send_json_response({'message': 'Task updated successfully'})
        except Exception as e:
            self.send_json_error(400, f"Invalid request: {str(e)}")

    def handle_update_status(self, task_id):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            if self.task_manager.update_task_status(task_id, data['status']):
                self.send_json_response({'message': 'Status updated successfully'})
            else:
                self.send_json_error(404, "Task not found")
        except Exception as e:
            self.send_json_error(400, f"Invalid request: {str(e)}")

    def handle_update_priority(self, task_id):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            if self.task_manager.update_task_priority(task_id, data['priority']):
                self.send_json_response({'message': 'Priority updated successfully'})
            else:
                self.send_json_error(404, "Task not found")
        except Exception as e:
            self.send_json_error(400, f"Invalid request: {str(e)}")

    def handle_delete_task(self, task_id):
        if self.task_manager.delete_task(task_id):
            self.send_json_response({'message': 'Task deleted successfully'})
        else:
            self.send_json_error(404, "Task not found")

    def task_to_dict(self, task):
        return {
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'priority': task.priority.value,
            'status': task.status.value,
            'created_at': task.created_at.isoformat(),
            'updated_at': task.updated_at.isoformat(),
            'due_date': task.due_date.isoformat() if task.due_date else None,
            'completed_at': task.completed_at.isoformat() if task.completed_at else None,
            'tags': task.tags,
            'is_overdue': task.is_overdue()
        }

    def send_json_error(self, status_code, message):
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'error': message}).encode('utf-8'))

    def send_json_response(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))


def run_server(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, TaskManagerHandler)
    print(f"Task Manager Web Server running on http://localhost:{port}")
    print("Open your browser and navigate to the URL above")
    print("Press Ctrl+C to stop the server")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
        httpd.shutdown()


if __name__ == '__main__':
    run_server()</content>
<parameter name="filePath">c:\Users\Andile\Downloads\ai-code-exercises-main (1)\ai-code-exercises-main\use-cases\code-algorithms\python\TaskManager\web.py