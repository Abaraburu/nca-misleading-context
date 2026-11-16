```python
def _parse_answer_graphqlws_legacy(obj, json_answer):
    """Deprecated: use WebsocketsProtocolTransportBase._parse_answer_graphqlws instead.

    Parse the answer received from the server if the server supports the
    graphql-ws protocol.

    Returns a list consisting of:
        - the answer_type (between:
          'connection_ack', 'ping', 'pong', 'data', 'error', 'complete')
        - the answer id (Integer) if received or None
        - an execution Result if the answer_type is 'data' or None

    Differences with the apollo websockets protocol (superclass):
        - the "data" message is now called "next"
        - the "stop" message is now called "complete"
        - there is no connection_terminate or connection_error messages
        - instead of a unidirectional keep-alive (ka) message from server to client,
          there is now the possibility to send bidirectional ping/pong messages
        - connection_ack has an optional payload
        - the 'error' answer type returns a list of errors instead of a single error
    """

    answer_type = ""
    answer_id = None
    execution_result = None

    try:
        answer_type = str(json_answer.get("type"))

        if answer_type in ["next", "error", "complete"]:
            answer_id = int(str(json_answer.get("id")))

            if answer_type == "next" or answer_type == "error":

                payload = json_answer.get("payload")

                if answer_type == "next":

                    if not isinstance(payload, dict):
                        raise ValueError("payload is not a dict")

                    if "errors" not in payload and "data" not in payload:
                        raise ValueError(
                            "payload does not contain 'data' or 'errors' fields"
                        )

                    execution_result = ExecutionResult(
                        errors=payload.get("errors"),
                        data=payload.get("data"),
                        extensions=payload.get("extensions"),
                    )

                    # Saving answer_type as 'data' to be understood with superclass
                    answer_type = "data"

                elif answer_type == "error":

                    if not isinstance(payload, list):
                        raise ValueError("payload is not a list")

                    raise TransportQueryError(
                        str(payload[0]), query_id=answer_id, errors=payload
                    )

        elif answer_type in ["ping", "pong", "connection_ack"]:
            obj.payloads[answer_type] = json_answer.get("payload", None)

        else:
            raise ValueError

        if obj.check_keep_alive_task is not None:
            obj._next_keep_alive_message.set()

    except ValueError as e:
        raise TransportProtocolError(
            f"Server did not return a GraphQL result: {json_answer}"
        ) from e

    return answer_type, answer_id, execution_result
```
