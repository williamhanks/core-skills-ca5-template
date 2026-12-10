# Events service contract

The local service exposes one collection endpoint for the dashboard.

| Item | Contract |
|---|---|
| HTTP method | `GET` |
| Endpoint path | `/api/events` |
| Successful status | `200 OK` |
| Response format | JSON object containing `source`, `count` and `events` |

The service can also return:

- `404 Not Found` when the requested API path is not defined;
- `422 Unprocessable Entity` when the clean CSV exists but fails service checks;
- `503 Service Unavailable` when the clean CSV has not been created.

The Bash check should test the contract above. The dashboard and service are supplied components and should not need to be rewritten.

