from flask import Flask, request, jsonify, Response
import json
import time
import uuid

app = Flask(__name__)

mock_responses = {
    'default': "default response content"
}

mock_model = 'gpt-4o'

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
        global mock_model
        mock_model = data['model']

    return jsonify({
        "message": "Configuration updated successfully",
        "request_content": request_content,
        "response_content": response_content
    }), 200

@app.route('/v1/chat/completions', methods=['POST'])
async def chat_completions():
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
    else:
        response_payload = {
            "id": f"chatcmpl-{uuid.uuid4()}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": mock_model,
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
    app.run(host='0.0.0.0', port=80, debug=True)
