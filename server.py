#!/usr/bin/env python3
# -*- coding: UTF-8 -*-
#
# Copyright (c) 2019-2025   Beijing Tingyu Technology Co., Ltd.
# Copyright (c) 2025        Lybic Development Team <team@lybic.ai, lybic@tingyutech.com>
# Copyright (c) 2025        Lu Yicheng <luyicheng@tingyutech.com>
#
# Author: AEnjoy <aenjoyable@163.com>
#
# These Terms of Service ("Terms") set forth the rules governing your access to and use of the website lybic.ai
# ("Website"), our web applications, and other services (collectively, the "Services") provided by Beijing Tingyu
# Technology Co., Ltd. ("Company," "we," "us," or "our"), a company registered in Haidian District, Beijing. Any
# breach of these Terms may result in the suspension or termination of your access to the Services.
# By accessing and using the Services and/or the Website, you represent that you are at least 18 years old,
# acknowledge that you have read and understood these Terms, and agree to be bound by them. By using or accessing
# the Services and/or the Website, you further represent and warrant that you have the legal capacity and authority
# to agree to these Terms, whether as an individual or on behalf of a company. If you do not agree to all of these
# Terms, do not access or use the Website or Services.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.

"""base.py holds the base client for Lybic API."""
import json
import time
import uuid

from flask import Flask, request, jsonify, Response

app = Flask(__name__)

mock_responses = {
    'default': "default response content"
}

configure = {
    'mock_model' : 'gpt-4o',
    'host': '0.0.0.0',
    'port': 80,
    'debug': True,
}

@app.route('/configure', methods=['POST'])
async def configure_response():
    """
    Request Body:
    {
        "request_content": "request",
        "response_content": "response",
        "model": "model-name"
    }
    """

    data = request.get_json()
    if not data or 'request_content' not in data or 'response_content' not in data:
        return jsonify({"error": "Invalid configuration format"}), 400

    request_content = data['request_content']
    response_content = data['response_content']

    mock_responses[request_content] = response_content
    mock_responses['default'] = response_content
    if 'model' in data:
        configure['mock_model'] = data['model']

    return jsonify({
        "message": "Configuration updated successfully",
        "request_content": request_content,
        "response_content": response_content
    }), 200

@app.route('/v1/chat/completions', methods=['POST'])
async def chat_completions():
    """
    Request Body:
    {
        "model": "model-name",
        "messages": [
            {
                "role": "user",
                "content": "request"
            }
        ],
        "stream": true
    }
    Return:

    """
    request_data = request.get_json()
    # get last message
    last_message = ""
    if request_data and 'messages' in request_data:
        for message in reversed(request_data['messages']):
            if message.get('role') == 'user':
                last_message = message.get('content')
                break

    response_content = mock_responses.get(last_message,mock_responses.get('default'))

    if request_data.get('stream'):
        def generate_stream():
            chat_id = f"chatcmpl-{uuid.uuid4()}"
            created_time = int(time.time())

            for char in response_content:
                chunk = {
                    "id": chat_id,
                    "object": "chat.completion.chunk",
                    "created": created_time,
                    "model": "gpt-3.5-turbo-mock",
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"content": char},
                            "finish_reason": None
                        }
                    ]
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                time.sleep(0.05)  # 模拟网络延迟

            final_chunk = {
                "id": chat_id,
                "object": "chat.completion.chunk",
                "created": created_time,
                "model": "gpt-3.5-turbo-mock",
                "choices": [
                    {
                        "index": 0,
                        "delta": {},
                        "finish_reason": "stop"
                    }
                ]
            }
            yield f"data: {json.dumps(final_chunk)}\n\n"
            yield "data: [DONE]\n\n"

        return Response(generate_stream(), mimetype='text/event-stream')

    response_payload = {
        "id": f"chatcmpl-{uuid.uuid4()}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": configure['mock_model'],
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": response_content
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": len(last_message),
            "completion_tokens": len(response_content),
            "total_tokens": len(last_message) + len(response_content)
        }
    }
    return jsonify(response_payload)

if __name__ == '__main__':
    app.run(host=configure['host'], port=configure['port'], debug=configure['debug'])
