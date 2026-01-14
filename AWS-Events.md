# AWS Event Payload Reference

This guide catalogues the AWS event payload samples bundled with CloudX. Each section
shows the raw JSON alongside a quick description of every field so you can craft mocks
or understand incoming events at a glance.

## Table of Contents

- [API Gateway REST (v1)](#api-gateway-rest-v1)
- [API Gateway HTTP (v2)](#api-gateway-http-v2)
- [Lambda Function URL](#lambda-function-url)
- [API Gateway WebSocket](#api-gateway-websocket)
- [EventBridge](#eventbridge)
- [DynamoDB Streams](#dynamodb-streams)
- [DynamoDB Streams with Windowing](#dynamodb-streams-with-windowing)
- [Kinesis Data Streams](#kinesis-data-streams)
- [Managed Streaming for Kafka (MSK)](#managed-streaming-for-kafka-msk)
- [Amazon S3 Notification](#amazon-s3-notification)
- [Amazon SNS Notification](#amazon-sns-notification)
- [Amazon SQS (Standard Queue)](#amazon-sqs-standard-queue)
- [Amazon SQS (FIFO Queue)](#amazon-sqs-fifo-queue)

## API Gateway REST (v1)

API Gateway REST (v1) events capture HTTP requests sent through the original REST interface, including headers, query and path data, and the full request context passed to Lambda integrations.

```json
{
    "resource": "/{proxy+}",
    "path": "",
    "httpMethod": "POST",
    "headers": {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
        "accept-encoding": "gzip, deflate, br",
        "accept-language": "en-US,en;q=0.9",
        "cookie": "s_fid=7AAB6XMPLAFD9BBF-0643XMPL09956DE2; regStatus=pre-register",
        "Host": "70ixmpl4fl.execute-api.us-east-2.amazonaws.com",
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "none",
        "upgrade-insecure-requests": "1",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.132 Safari/537.36",
        "X-Amzn-Trace-Id": "Root=1-5e66d96f-7491f09xmpl79d18acf3d050",
        "X-Forwarded-For": "52.255.255.12",
        "X-Forwarded-Port": "443",
        "X-Forwarded-Proto": "https"
    },
    "multiValueHeaders": {
        "Content-Type": [
            "application/json"
        ],
        "accept": [
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9"
        ],
        "accept-encoding": [
            "gzip, deflate, br"
        ],
        "accept-language": [
            "en-US,en;q=0.9"
        ],
        "cookie": [
            "s_fid=7AABXMPL1AFD9BBF-0643XMPL09956DE2; regStatus=pre-register;"
        ],
        "Host": [
            "70ixmpl4fl.execute-api.ca-central-1.amazonaws.com"
        ],
        "sec-fetch-dest": [
            "document"
        ],
        "sec-fetch-mode": [
            "navigate"
        ],
        "sec-fetch-site": [
            "none"
        ],
        "upgrade-insecure-requests": [
            "1"
        ],
        "User-Agent": [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.132 Safari/537.36"
        ],
        "X-Amzn-Trace-Id": [
            "Root=1-5e66d96f-7491f09xmpl79d18acf3d050"
        ],
        "X-Forwarded-For": [
            "52.255.255.12"
        ],
        "X-Forwarded-Port": [
            "443"
        ],
        "X-Forwarded-Proto": [
            "https"
        ]
    },
    "queryStringParameters": null,
    "multiValueQueryStringParameters": null,
    "pathParameters": {
        "path_param": "apigatewayV1"
    },
    "stageVariables": null,
    "requestContext": {
        "resourceId": "2gxmpl",
        "resourcePath": "/",
        "httpMethod": "GET",
        "extendedRequestId": "JJbxmplHYosFVYQ=",
        "requestTime": "10/Mar/2020:00:03:59 +0000",
        "path": "/route/",
        "accountId": "123456789012",
        "protocol": "HTTP/1.1",
        "stage": "Prod",
        "domainPrefix": "70ixmpl4fl",
        "requestTimeEpoch": 1583798639428,
        "requestId": "77375676-xmpl-4b79-853a-f982474efe18",
        "identity": {
            "cognitoIdentityPoolId": null,
            "accountId": null,
            "cognitoIdentityId": null,
            "caller": null,
            "sourceIp": "52.255.255.12",
            "principalOrgId": null,
            "accessKey": null,
            "cognitoAuthenticationType": null,
            "cognitoAuthenticationProvider": null,
            "userArn": null,
            "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.132 Safari/537.36",
            "user": null
        },
        "domainName": "70ixmpl4fl.execute-api.us-east-2.amazonaws.com",
        "apiId": "70ixmpl4fl"
    },
    "body": "{\"foo\":\"bar\"}",
    "isBase64Encoded": false
}
```

| Path | Description |
| --- | --- |
| `resource` | Route template matched by the REST API stage (for example `/{proxy+}`). |
| `path` | Raw request path portion that was matched. Empty string means root. |
| `httpMethod` | HTTP verb used by the caller (GET, POST, …). |
| `headers.*` | Single-value header map with canonical casing (e.g. `Host`, `User-Agent`). |
| `multiValueHeaders.*` | Header map retaining all supplied values as lists. |
| `queryStringParameters` | Dict of first query value per name or `null` when absent. |
| `multiValueQueryStringParameters` | Dict of all query values per name or `null`. |
| `pathParameters.*` | Named path parameter values captured from the route. |
| `stageVariables` | Stage variable key/value pairs when configured, otherwise `null`. |
| `requestContext.resourceId` | API Gateway resource identifier backing the route. |
| `requestContext.resourcePath` | Registered resource path template. |
| `requestContext.httpMethod` | Method configured on the resource. |
| `requestContext.extendedRequestId` | Optional internal request id for tracing. |
| `requestContext.requestTime` / `requestTimeEpoch` | Human readable and epoch timestamps for the request. |
| `requestContext.accountId` | AWS account number owning the API. |
| `requestContext.protocol` | HTTP protocol string, e.g. `HTTP/1.1`. |
| `requestContext.stage` | Stage name (e.g. `Prod`). |
| `requestContext.domainPrefix` / `domainName` | Hostname pieces for the invoke URL. |
| `requestContext.requestId` | Public request identifier. |
| `requestContext.identity.*` | Caller identity details (IP, headers, Cognito info). |
| `requestContext.apiId` | API identifier for the REST API. |
| `body` | Raw request payload string (often JSON). |
| `isBase64Encoded` | Boolean indicating whether `body` is Base64 encoded. |

## API Gateway HTTP (v2)

HTTP API (v2) events come from API Gateway's modern HTTP APIs and provide a streamlined request envelope with route details, headers, and identity information for Lambda handlers.

```json
{
  "version": "2.0",
  "routeKey": "$default",
  "rawPath": "/test/aaaa",
  "rawQueryString": "name=John&age=30",
  "headers": {
    "content-length": "0",
    "x-amzn-tls-version": "TLSv1.3",
    "x-forwarded-proto": "https",
    "postman-token": "839896b5-5a62-4e34-9e8c-7957c760c7bb",
    "x-forwarded-port": "443",
    "x-forwarded-for": "95.35.188.5",
    "accept": "*/*",
    "x-amzn-tls-cipher-suite": "TLS_AES_128_GCM_SHA256",
    "x-amzn-trace-id": "Root=1-673895e6-279c424317104ed14f87b3c8",
    "host": "cdxy7y2mbb66no5h7mvnguf4bu0tmllh.lambda-url.eu-west-1.on.aws",
    "cache-control": "no-cache",
    "accept-encoding": "gzip, deflate, br",
    "user-agent": "PostmanRuntime/7.42.0"
  },
  "queryStringParameters": {
    "name": "John",
    "age": "30"
  },
  "requestContext": {
    "accountId": "anonymous",
    "apiId": "cdxy7y2mbb66no5h7mvnguf4bu0tmllh",
    "domainName": "70ixmpl4fl.execute-api.us-east-2.amazonaws.com",
    "domainPrefix": "cdxy7y2mbb66no5h7mvnguf4bu0tmllh",
    "http": {
      "method": "POST",
      "path": "/test/route",
      "protocol": "HTTP/1.1",
      "sourceIp": "95.35.188.5",
      "userAgent": "PostmanRuntime/7.42.0"
    },
    "requestId": "0cb9799b-41a0-4bfe-b4b9-0bf034ad775c",
    "routeKey": "$default",
    "stage": "$default",
    "time": "16/Nov/2024:12:53:58 +0000",
    "timeEpoch": 1731761638365
  },
  "body": "{\"foo\":\"bar\"}",
  "isBase64Encoded": false
}
```

| Path | Description |
| --- | --- |
| `version` | Event schema version (`2.0` for HTTP APIs). |
| `routeKey` | Matched route key (`$default`, `POST /items`, …). |
| `rawPath` | Client-supplied URL path, before parameter decoding. |
| `rawQueryString` | Full URL query string exactly as received. |
| `headers.*` | Normalised header map with single values. |
| `queryStringParameters.*` | Decoded query parameters (string values). |
| `requestContext.accountId` | Account that owns the API (often `anonymous` for HTTP APIs). |
| `requestContext.apiId` | API identifier. |
| `requestContext.domainName` / `domainPrefix` | Fully qualified domain and its prefix. |
| `requestContext.http.method` | HTTP verb issued by the caller. |
| `requestContext.http.path` | Route path that resolved the request. |
| `requestContext.http.protocol` | HTTP protocol string. |
| `requestContext.http.sourceIp` | Client IP address. |
| `requestContext.http.userAgent` | User agent supplied by the client. |
| `requestContext.requestId` | Unique ID for the request. |
| `requestContext.stage` | Stage name (`$default` for HTTP APIs). |
| `requestContext.time` / `timeEpoch` | Timestamp string and epoch milliseconds. |
| `body` | Raw payload string. |
| `isBase64Encoded` (when present) | Indicates whether the body is Base64 encoded. |

## Lambda Function URL

Lambda Function URL events represent direct HTTPS invocations of a function through its dedicated URL, mirroring the HTTP API payload while pointing domain fields at the function URL host.

```json
{
  "version": "2.0",
  "routeKey": "$default",
  "rawPath": "/test/aaaa",
  "rawQueryString": "name=John&age=30",
  "headers": {
    "content-length": "0",
    "x-amzn-tls-version": "TLSv1.3",
    "x-forwarded-proto": "https",
    "postman-token": "839896b5-5a62-4e34-9e8c-7957c760c7bb",
    "x-forwarded-port": "443",
    "x-forwarded-for": "95.35.188.5",
    "accept": "*/*",
    "x-amzn-tls-cipher-suite": "TLS_AES_128_GCM_SHA256",
    "x-amzn-trace-id": "Root=1-673895e6-279c424317104ed14f87b3c8",
    "host": "cdxy7y2mbb66no5h7mvnguf4bu0tmllh.lambda-url.eu-west-1.on.aws",
    "cache-control": "no-cache",
    "accept-encoding": "gzip, deflate, br",
    "user-agent": "PostmanRuntime/7.42.0"
  },
  "queryStringParameters": {
    "name": "John",
    "age": "30"
  },
  "requestContext": {
    "accountId": "anonymous",
    "apiId": "cdxy7y2mbb66no5h7mvnguf4bu0tmllh",
    "domainName": "cdxy7y2mbb66no5h7mvnguf4bu0tmllh.lambda-url.eu-west-1.on.aws",
    "domainPrefix": "cdxy7y2mbb66no5h7mvnguf4bu0tmllh",
    "http": {
      "method": "POST",
      "path": "/test/aaaa",
      "protocol": "HTTP/1.1",
      "sourceIp": "95.35.188.5",
      "userAgent": "PostmanRuntime/7.42.0"
    },
    "requestId": "0cb9799b-41a0-4bfe-b4b9-0bf034ad775c",
    "routeKey": "$default",
    "stage": "$default",
    "time": "16/Nov/2024:12:53:58 +0000",
    "timeEpoch": 1731761638365
  },
  "body": "{\"foo\":\"bar\"}",
  "isBase64Encoded": false
}
```

| Path | Description |
| --- | --- |
| `version`, `routeKey`, `rawPath`, `rawQueryString` | Same semantics as HTTP API events. |
| `headers.*` | Request headers forwarded by the Lambda URL front-end. |
| `queryStringParameters.*` | Query parameters defined on the URL. |
| `requestContext.accountId` | Always `anonymous` for Lambda URLs. |
| `requestContext.apiId` | Internal identifier assigned to the URL. |
| `requestContext.domainName` / `domainPrefix` | Fully qualified Lambda URL hostname. |
| `requestContext.http.*` | HTTP request metadata (method, path, protocol, source IP, UA). |
| `requestContext.requestId` | Unique Lambda URL invocation identifier. |
| `requestContext.stage` | Always `$default`. |
| `requestContext.time` / `timeEpoch` | Request timestamps. |
| `body` | Request body string. |
| `isBase64Encoded` | Indicates whether the body is Base64 encoded. |

## API Gateway WebSocket

API Gateway WebSocket events deliver messages from connected clients to Lambda handlers, including headers, connection identifiers, and route information for the active channel.

```json
{
    "headers": {
        "Host": "hchee3i320.execute-api.eu-west-1.amazonaws.com",
        "Sec-WebSocket-Extensions": "permessage-deflate; client_max_window_bits",
        "Sec-WebSocket-Key": "ILG/Xr6PXqv+helyQNpLtw==",
        "Sec-WebSocket-Version": "13",
        "X-Amzn-Trace-Id": "Root=1-655c7208-33200de01106aef03f4595d9",
        "X-Forwarded-For": "212.117.155.194",
        "X-Forwarded-Port": "443",
        "X-Forwarded-Proto": "https"
    },
    "multiValueHeaders": {
        "Host": [
            "hchee3i320.execute-api.eu-west-1.amazonaws.com"
        ],
        "Sec-WebSocket-Extensions": [
            "permessage-deflate; client_max_window_bits"
        ],
        "Sec-WebSocket-Key": [
            "ILG/Xr6PXqv+helyQNpLtw=="
        ],
        "Sec-WebSocket-Version": [
            "13"
        ],
        "X-Amzn-Trace-Id": [
            "Root=1-655c7208-33200de01106aef03f4595d9"
        ],
        "X-Forwarded-For": [
            "212.117.155.194"
        ],
        "X-Forwarded-Port": [
            "443"
        ],
        "X-Forwarded-Proto": [
            "https"
        ]
    },
    "queryStringParameters": {
        "Auth": "24d0e62b-2e11-44ab-8349-4623a58c8d01",
        "PhoneInternationalFormat": "972502130906",
        "SocketToken": "693a5739-3e35-4afd-b2b3-51f3ec637875"
    },
    "multiValueQueryStringParameters": {
        "Auth": [
            "24d0e62b-2e11-44ab-8349-4623a58c8d01"
        ],
        "PhoneInternationalFormat": [
            "972502130906"
        ],
        "SocketToken": [
            "693a5739-3e35-4afd-b2b3-51f3ec637875"
        ]
    },
    "requestContext": {
        "routeKey": "$connect",
        "authorizer": {
            "principalId": "user",
            "integrationLatency": 1542
        },
        "eventType": "CONNECT",
        "extendedRequestId": "OvbBWGuyDoEFiWQ=",
        "requestTime": "21/Nov/2023:09:02:00 +0000",
        "messageDirection": "IN",
        "stage": "Int",
        "connectedAt": 1700557320348,
        "requestTimeEpoch": 1700557320349,
        "identity": {
            "sourceIp": "212.117.155.194"
        },
        "requestId": "OvbBWGuyDoEFiWQ=",
        "domainName": "hchee3i320.execute-api.eu-west-1.amazonaws.com",
        "connectionId": "OvbBWe9rjoECFBQ=",
        "apiId": "hchee3i320"
    },
    "isBase64Encoded": false
}
```

| Path | Description |
| --- | --- |
| `headers.*` | Connection request headers such as WebSocket key and version. |
| `multiValueHeaders.*` | Multi-value representation of the same headers. |
| `queryStringParameters.*` | First value for connection query parameters. |
| `multiValueQueryStringParameters.*` | All values for each query parameter key. |
| `requestContext.routeKey` | Route key for the current message (`$connect`, `$default`, etc.). |
| `requestContext.authorizer.*` | Principal info returned by a custom authorizer (if any). |
| `requestContext.eventType` | Type of websocket event (`CONNECT`, `MESSAGE`, `DISCONNECT`). |
| `requestContext.extendedRequestId` | Optional internal tracking id. |
| `requestContext.requestTime` / `requestTimeEpoch` | Human readable and epoch timestamps. |
| `requestContext.messageDirection` | `IN` for client-to-server, `OUT` otherwise. |
| `requestContext.stage` | Deployment stage (e.g. `Int`). |
| `requestContext.connectedAt` | Epoch millis when the connection was established. |
| `requestContext.identity.sourceIp` | Client IP address. |
| `requestContext.requestId` | Unique identifier for the connection event. |
| `requestContext.domainName` | WebSocket API endpoint hostname. |
| `requestContext.connectionId` | Connection identifier used for callbacks. |
| `requestContext.apiId` | API Gateway WebSocket API id. |
| `isBase64Encoded` | Indicates whether the payload (when present) is Base64 encoded. |

## EventBridge

EventBridge events represent messages published to an event bus and routed by a rule, carrying source, detail type, account, and the custom detail payload that triggered the target.

```json
{
  "version": "0",
  "id": "A unique identifier for the event",
  "detail-type": "kind of event",
  "source": "service that generated the event",
  "account": "ARN-AWS-account",
  "time": "The time the event occurred in ISO 8601 format",
  "region": "The AWS region where the event originated",
  "resources": [
    "An array of ARNs that are involved in the event"
  ],
  "detail": {
    "JSON object": "A JSON object that contains information specific to the event"
  }
}
```

| Path | Description |
| --- | --- |
| `version` | EventBridge envelope version (currently `0`). |
| `id` | Unique identifier assigned to this event. |
| `detail-type` | Name categorising the event (e.g. `order.created`). |
| `source` | Service or custom source that emitted the event. |
| `account` | AWS account ID where the event originated. |
| `time` | ISO8601 timestamp for when the event was generated. |
| `region` | AWS region of the originating service. |
| `resources[]` | ARNs associated with the event (targets, related entities). |
| `detail` | JSON object containing the domain-specific payload. |

## DynamoDB Streams

DynamoDB Streams events deliver change records whenever items in a table are created, updated, or deleted, including the keys, images, and metadata needed to process the mutation in Lambda.

```json
{
  "Records": [
    {
      "eventID": "A unique identifier for this event.",
      "eventVersion": "The version of the event format, usually '1.0'.",
      "dynamodb": {
        "Keys": {
          "PartitionKeyName": {
            "S": "The partition key value of the modified item."
          },
          "SortKeyName": {
            "N": "The sort key value of the modified item (if applicable)."
          }
        },
        "NewImage": {
          "AttributeName": {
            "S": "The new value of the attribute after the event."
          }
        },
        "OldImage": {
          "AttributeName": {
            "S": "The previous value of the attribute before the event."
          }
        },
        "SequenceNumber": "A unique number for ordering events in the stream.",
        "SizeBytes": "The size of the record in bytes.",
        "StreamViewType": "The type of data captured (e.g., NEW_IMAGE, OLD_IMAGE)."
      },
      "awsRegion": "The AWS region where the table resides.",
      "eventName": "The type of operation: INSERT, MODIFY, or REMOVE.",
      "eventSourceARN": "The ARN of the DynamoDB stream.",
      "eventSource": "The source of the event, always 'aws:dynamodb'.",
      "eventTime": "The time when the event occurred, in ISO 8601 format."
    }
  ]
}
```

| Path | Description |
| --- | --- |
| `Records[]` | Array of stream records that triggered the Lambda. |
| `Records[].eventID` | Unique identifier for the stream record. |
| `Records[].eventVersion` | Stream event schema version (`1.0`). |
| `Records[].eventName` | Operation type (`INSERT`, `MODIFY`, `REMOVE`). |
| `Records[].eventSource` | Always `aws:dynamodb` for stream events. |
| `Records[].eventSourceARN` | ARN of the DynamoDB stream. |
| `Records[].eventTime` | ISO8601 timestamp for the mutation. |
| `Records[].awsRegion` | AWS region of the DynamoDB table. |
| `Records[].dynamodb.Keys` | Primary key attributes for the item (partition/sort keys). |
| `Records[].dynamodb.NewImage` | Attribute map after the change (when available). |
| `Records[].dynamodb.OldImage` | Attribute map before the change (when available). |
| `Records[].dynamodb.SequenceNumber` | Stream sequence number for ordering. |
| `Records[].dynamodb.SizeBytes` | Size of the record, in bytes. |
| `Records[].dynamodb.StreamViewType` | Stream view (`NEW_IMAGE`, `OLD_IMAGE`, etc.). |

## DynamoDB Streams with Windowing

DynamoDB Streams windowed events batch multiple records over a tumbling window, adding window metadata so Lambda can process grouped table changes together.

```json
{
  "Records": [
    {
      "eventID": "1",
      "eventName": "INSERT",
      "eventVersion": "1.0",
      "eventSource": "aws:dynamodb",
      "awsRegion": "us-east-1",
      "dynamodb": {
        "Keys": {
          "Id": {
            "N": "101"
          }
        },
        "NewImage": {
          "Message": {
            "S": "New item!"
          },
          "Id": {
            "N": "101"
          }
        },
        "SequenceNumber": "111",
        "SizeBytes": 26,
        "StreamViewType": "NEW_AND_OLD_IMAGES"
      },
      "eventSourceARN": "stream-ARN"
    },
    {
      "eventID": "2",
      "eventName": "MODIFY",
      "eventVersion": "1.0",
      "eventSource": "aws:dynamodb",
      "awsRegion": "us-east-1",
      "dynamodb": {
        "Keys": {
          "Id": {
            "N": "101"
          }
        },
        "NewImage": {
          "Message": {
            "S": "This item has changed"
          },
          "Id": {
            "N": "101"
          }
        },
        "OldImage": {
          "Message": {
            "S": "New item!"
          },
          "Id": {
            "N": "101"
          }
        },
        "SequenceNumber": "222",
        "SizeBytes": 59,
        "StreamViewType": "NEW_AND_OLD_IMAGES"
      },
      "eventSourceARN": "stream-ARN"
    },
    {
      "eventID": "3",
      "eventName": "REMOVE",
      "eventVersion": "1.0",
      "eventSource": "aws:dynamodb",
      "awsRegion": "us-east-1",
      "dynamodb": {
        "Keys": {
          "Id": {
            "N": "101"
          }
        },
        "OldImage": {
          "Message": {
            "S": "This item has removed"
          },
          "Id": {
            "N": "101"
          }
        },
        "SequenceNumber": "333",
        "SizeBytes": 38,
        "StreamViewType": "NEW_AND_OLD_IMAGES"
      },
      "eventSourceARN": "stream-ARN"
    }
  ],
  "window": {
    "start": "2020-07-30T17:00:00Z",
    "end": "2020-07-30T17:05:00Z"
  },
  "state": {
    "1": "state1"
  },
  "shardId": "shard123456789",
  "eventSourceARN": "stream-ARN",
  "isFinalInvokeForWindow": false,
  "isWindowTerminatedEarly": false
}
```

| Path | Description |
| --- | --- |
| `Records[]` | Batch of stream records delivered in the window. |
| `Records[].eventID` / `eventName` / `eventVersion` | Record identifier, change type, and schema version. |
| `Records[].eventSource` / `awsRegion` / `eventSourceARN` | Source metadata for the table stream. |
| `Records[].dynamodb.Keys` | Primary key values for the item. |
| `Records[].dynamodb.NewImage` | Attribute map after the change (if applicable). |
| `Records[].dynamodb.OldImage` | Attribute map before the change (if applicable). |
| `Records[].dynamodb.SequenceNumber` | Ordering sequence within the stream. |
| `Records[].dynamodb.SizeBytes` | Record size in bytes. |
| `Records[].dynamodb.StreamViewType` | Stream view configured on the table. |
| `window.start` / `window.end` | Time window boundaries for the batch delivery. |
| `state` | Persistent per-key state object supplied to windowed functions. |
| `shardId` | Kinesis-shard style identifier for the stream segment processed. |
| `eventSourceARN` | ARN for the DynamoDB stream associated with the window. |
| `isFinalInvokeForWindow` | Boolean flag indicating the last invoke for the window. |
| `isWindowTerminatedEarly` | True when the window closed before reaching end time. |

## Kinesis Data Streams

Kinesis Data Streams events batch together records from a shard when Lambda polls the stream, providing payload bytes, partition keys, and arrival metadata for each record.

```json
{
  "Records": [
    {
      "kinesis": {
        "kinesisSchemaVersion": "1.0",
        "partitionKey": "partitionKey-1",
        "sequenceNumber": "49590338271490256608559692538361571095921575989136588898",
        "data": "SGVsbG8gd29ybGQ=",
        "approximateArrivalTimestamp": 1545084650.987
      },
      "eventSource": "aws:kinesis",
      "eventVersion": "1.0",
      "eventID": "shardId-000000000000:49590338271490256608559692538361571095921575989136588898",
      "eventName": "aws:kinesis:record",
      "invokeIdentityArn": "arn:aws:iam::123456789012:role/lambda-role",
      "awsRegion": "us-east-1",
      "eventSourceARN": "arn:aws:kinesis:us-east-1:123456789012:stream/example-stream-name"
    }
  ]
}
```

| Path | Description |
| --- | --- |
| `Records[]` | Collection of records fetched from the stream. |
| `Records[].kinesis.partitionKey` | Partition key that routed the record. |
| `Records[].kinesis.sequenceNumber` | Unique sequence number within the shard. |
| `Records[].kinesis.data` | Base64-encoded record payload. |
| `Records[].kinesis.approximateArrivalTimestamp` | Arrival time (epoch seconds). |
| `Records[].eventSource` | Always `aws:kinesis`. |
| `Records[].eventName` | Event type, typically `aws:kinesis:record`. |
| `Records[].invokeIdentityArn` | IAM role used to read from the stream. |
| `Records[].awsRegion` | Region hosting the stream. |
| `Records[].eventSourceARN` | ARN of the stream. |

## Managed Streaming for Kafka (MSK)

MSK events carry batches of Kafka records read from an AWS-managed cluster, with topic, partition, offset, and base64-encoded key/value data for each message.

```json
{
  "eventSource": "aws:kafka",
  "eventSourceArn": "arn:aws:kafka:region:account-id:cluster/cluster-name/cluster-id",
  "records": {
    "topic-name-0": [
      {
        "topic": "topic-name",
        "partition": 0,
        "offset": 15,
        "timestamp": 1625812345678,
        "timestampType": "CREATE_TIME",
        "key": "base64-encoded-key",
        "value": "base64-encoded-value"
      }
    ]
  }
}
```

| Path | Description |
| --- | --- |
| `eventSource` | Always `aws:kafka` for MSK triggers. |
| `eventSourceArn` | ARN of the MSK cluster that triggered the Lambda. |
| `records` | Dictionary keyed by `<topic>-<partition>` containing batches. |
| `records[].[].topic` | Kafka topic name. |
| `records[].[].partition` | Numeric partition identifier. |
| `records[].[].offset` | Offset of the message within the partition. |
| `records[].[].timestamp` | Epoch milliseconds when the record was created. |
| `records[].[].timestampType` | Indicates how the timestamp was set (`CREATE_TIME`, etc.). |
| `records[].[].key` | Base64-encoded Kafka message key (nullable). |
| `records[].[].value` | Base64-encoded Kafka message payload. |

## Amazon S3 Notification

Amazon S3 notification events fire when objects change in a bucket and an event destination such as Lambda is configured, providing bucket metadata, object keys, and request details.

```json
{
  "Records": [
    {
      "eventVersion": "The version of the event format, usually '2.1'.",
      "eventSource": "The source of the event, always 'aws:s3' for S3 events.",
      "awsRegion": "The AWS region where the S3 bucket resides, e.g., 'us-east-2'.",
      "eventTime": "The time the event occurred, in ISO 8601 format.",
      "eventName": "The type of event, e.g., 'ObjectCreated:Put' or 'ObjectRemoved:Delete'.",
      "userIdentity": {
        "principalId": "The AWS principal that performed the action."
      },
      "requestParameters": {
        "sourceIPAddress": "The IP address of the entity that made the request."
      },
      "responseElements": {
        "x-amz-request-id": "A unique request ID assigned by AWS.",
        "x-amz-id-2": "A secondary unique request ID for debugging."
      },
      "s3": {
        "s3SchemaVersion": "The version of the S3 event schema, usually '1.0'.",
        "configurationId": "The ID of the S3 event configuration that triggered the event.",
        "bucket": {
          "name": "The name of the S3 bucket where the event occurred.",
          "ownerIdentity": {
            "principalId": "The AWS principal that owns the bucket."
          },
          "arn": "The ARN of the S3 bucket."
        },
        "object": {
          "key": "The key (path) of the object involved in the event.",
          "size": "The size of the object in bytes.",
          "eTag": "The ETag (MD5 hash) of the object.",
          "sequencer": "A unique identifier for sequencing events for the same object."
        }
      }
    }
  ]
}
```

| Path | Description |
| --- | --- |
| `Records[]` | Array of S3 event records. |
| `Records[].eventVersion` | Schema version for the S3 event (`2.1`). |
| `Records[].eventSource` | Always `aws:s3`. |
| `Records[].awsRegion` | Region hosting the bucket. |
| `Records[].eventTime` | ISO8601 timestamp when the change occurred. |
| `Records[].eventName` | Event type (e.g. `ObjectCreated:Put`). |
| `Records[].userIdentity.principalId` | Principal that performed the action. |
| `Records[].requestParameters.sourceIPAddress` | Caller IP address. |
| `Records[].responseElements.*` | AWS request identifiers useful for support. |
| `Records[].s3.s3SchemaVersion` | Version of the S3-specific payload schema. |
| `Records[].s3.configurationId` | ID of the event notification configuration. |
| `Records[].s3.bucket.name` | Bucket name involved in the event. |
| `Records[].s3.bucket.ownerIdentity.principalId` | Owner account ID for the bucket. |
| `Records[].s3.bucket.arn` | ARN of the bucket. |
| `Records[].s3.object.key` | Object key (URL encoded). |
| `Records[].s3.object.size` | Object size in bytes. |
| `Records[].s3.object.eTag` | Object ETag hash. |
| `Records[].s3.object.sequencer` | Unique identifier for ordering events per object. |

## Amazon SNS Notification

Amazon SNS notification events invoke Lambda subscriptions with the published message, topic metadata, and subscription identifiers so handlers can process fan-out messages.

```json
{
  "Records": [
    {
      "eventVersion": "1.0",
      "eventSubscriptionArn": "arn:aws:sns:us-east-2:123456789012:sns-lambda:21be56ed-a058-49f5-8c98-aedd2564c486",
      "eventSource": "aws:sns",
      "Sns": {
        "SignatureVersion": "1",
        "Timestamp": "2019-01-02T12:45:07.000Z",
        "Signature": "tcc6faL2yUC6dgZdmrwh1Y4cGa/ebXEkAi6RibDsvpi+tE/1+82j...65r==",
        "SigningCertUrl": "https://sns.us-east-2.amazonaws.com/SimpleNotificationService-ac565b8b1a6c5d002d285f9598aa1d9b.pem",
        "MessageId": "95df01b4-ee98-5cb9-9903-4c221d41eb5e",
        "Message": "Hello from SNS!",
        "MessageAttributes": {
          "Test": {
            "Type": "String",
            "Value": "TestString"
          },
          "TestBinary": {
            "Type": "Binary",
            "Value": "TestBinary"
          }
        },
        "Type": "Notification",
        "UnsubscribeUrl": "https://sns.us-east-2.amazonaws.com/?Action=Unsubscribe&amp;SubscriptionArn=arn:aws:sns:us-east-2:123456789012:test-lambda:21be56ed-a058-49f5-8c98-aedd2564c486",
        "TopicArn": "arn:aws:sns:us-east-2:123456789012:topic-sns",
        "Subject": "subject-sns"
      }
    }
  ]
}
```

| Path | Description |
| --- | --- |
| `Records[]` | Array of SNS deliveries bundled in the invoke. |
| `Records[].eventVersion` | Event schema version (`1.0`). |
| `Records[].eventSubscriptionArn` | ARN of the subscription that delivered the message. |
| `Records[].eventSource` | Always `aws:sns`. |
| `Records[].Sns.SignatureVersion` | Version of the signature in the message. |
| `Records[].Sns.Timestamp` | ISO8601 publish timestamp. |
| `Records[].Sns.Signature` | Cryptographic signature validating the message. |
| `Records[].Sns.SigningCertUrl` | URL to the certificate used to verify the signature. |
| `Records[].Sns.MessageId` | Unique identifier for the message. |
| `Records[].Sns.TopicArn` | ARN of the SNS topic. |
| `Records[].Sns.Subject` | Optional subject line provided by the publisher. |
| `Records[].Sns.Message` | Raw message payload (string). |
| `Records[].Sns.MessageAttributes.*` | Optional key/value attributes attached to the message. |
| `Records[].Sns.Type` | Message type, usually `Notification`. |
| `Records[].Sns.UnsubscribeUrl` | Link the subscriber can use to unsubscribe. |

## Amazon SQS (Standard Queue)

Amazon SQS standard queue events deliver batches of queued messages to Lambda pollers, including message bodies, system attributes, and identifiers required for deletes or visibility changes.

```json
{
  "Records": [
    {
      "messageId": "A unique identifier for the message, assigned by Amazon SQS when the message is added to the queue.",
      "receiptHandle": "A token used for deleting or changing the visibility timeout of the message.",
      "body": "The content of the message in string format, typically a JSON string.",
      "attributes": {
        "ApproximateReceiveCount": "The number of times the message has been received and not deleted.",
        "SentTimestamp": "The timestamp (in epoch milliseconds) when the message was sent to the queue.",
        "SenderId": "The AWS account ID of the message sender.",
        "ApproximateFirstReceiveTimestamp": "The timestamp (in epoch milliseconds) when the message was first received by the queue."
      },
      "messageAttributes": "dictinory of custom metadata attributes assigned to the message, if any.",
      "md5OfBody": "The MD5 checksum of the message body for verifying its integrity.",
      "eventSource": "The source of the event. For SQS messages, this is always 'aws:sqs'.",
      "eventSourceARN": "The Amazon Resource Name (ARN) of the SQS queue where the message resides.",
      "awsRegion": "The AWS region where the SQS queue is located."
    }
  ]
}
```

| Path | Description |
| --- | --- |
| `Records[]` | Array of SQS messages delivered in the batch. |
| `Records[].messageId` | Unique identifier assigned by SQS when the message was enqueued. |
| `Records[].receiptHandle` | Token required to delete the message from the queue. |
| `Records[].body` | Message payload string (often JSON). |
| `Records[].attributes.ApproximateReceiveCount` | Number of receives without deletion. |
| `Records[].attributes.SentTimestamp` | Epoch milliseconds when the message was sent. |
| `Records[].attributes.SenderId` | AWS account ID of the sender. |
| `Records[].attributes.ApproximateFirstReceiveTimestamp` | Epoch ms of the first receive. |
| `Records[].messageAttributes` | Optional custom metadata defined when sending the message. |
| `Records[].md5OfBody` | MD5 checksum of `body` for integrity checks. |
| `Records[].eventSource` | Always `aws:sqs`. |
| `Records[].eventSourceARN` | ARN of the queue. |
| `Records[].awsRegion` | Region hosting the queue. |

## Amazon SQS (FIFO Queue)

Amazon SQS FIFO queue events provide ordered message batches with additional sequencing and deduplication metadata so Lambda handlers can preserve strict message ordering.

```json
{
  "Records": [
    {
      "messageId": "11d6ee51-4cc7-4302-9e22-aaaaaaaaaaa1",
      "receiptHandle": "AQEBBX8nesZEXmkhsmZeyIE8iQAMig7qw...",
      "body": "{\"foo\":\"1\"}",
      "attributes": {
        "ApproximateReceiveCount": "1",
        "SentTimestamp": "1573251510774",
        "SequenceNumber": "18849496460467696128",
        "MessageGroupId": "1",
        "SenderId": "AIDAIO23YVJENQZJOL4VO",
        "MessageDeduplicationId": "1",
        "ApproximateFirstReceiveTimestamp": "1573251510774"
      },
      "messageAttributes": {},
      "md5OfBody": "e4e68fb7bd0e697a0ae8f1bb342846b3",
      "eventSource": "aws:sqs",
      "eventSourceARN": "arn:aws:sqs:us-east-2:123456789012:handler-sqs",
      "awsRegion": "us-east-2"
    },
    {
      "messageId": "11d6ee51-4cc7-4302-9e22-aaaaaaaaaaa2",
      "receiptHandle": "AQEBBX8nesZEXmkhsmZeyIE8iQAMig7qw...",
      "body": "{\"foo\":\"2\"}",
      "attributes": {
        "ApproximateReceiveCount": "1",
        "SentTimestamp": "1573251510774",
        "SequenceNumber": "18849496460467696128",
        "MessageGroupId": "1",
        "SenderId": "AIDAIO23YVJENQZJOL4VO",
        "MessageDeduplicationId": "1",
        "ApproximateFirstReceiveTimestamp": "1573251510774"
      },
      "messageAttributes": {},
      "md5OfBody": "e4e68fb7bd0e697a0ae8f1bb342846b3",
      "eventSource": "aws:sqs",
      "eventSourceARN": "arn:aws:sqs:us-east-2:123456789012:handler-sqs",
      "awsRegion": "us-east-2"
    }
  ]
}
```

| Path | Description |
| --- | --- |
| `Records[]` | Batch of FIFO queue messages. |
| `Records[].messageId` | Unique identifier for the message. |
| `Records[].receiptHandle` | Receipt token used for deletes or visibility changes. |
| `Records[].body` | Serialized payload string. |
| `Records[].attributes.ApproximateReceiveCount` | Number of deliveries attempted. |
| `Records[].attributes.SentTimestamp` | Epoch ms when the message was produced. |
| `Records[].attributes.SequenceNumber` | FIFO sequence number for the message. |
| `Records[].attributes.MessageGroupId` | Group identifier that preserves ordering. |
| `Records[].attributes.SenderId` | AWS account ID of the sender. |
| `Records[].attributes.MessageDeduplicationId` | Deduplication token used by FIFO queues. |
| `Records[].attributes.ApproximateFirstReceiveTimestamp` | First receive epoch ms. |
| `Records[].messageAttributes` | Optional custom metadata values. |
| `Records[].md5OfBody` | MD5 checksum of the body. |
| `Records[].eventSource` | Always `aws:sqs`. |
| `Records[].eventSourceARN` | ARN of the FIFO queue. |
| `Records[].awsRegion` | Region hosting the queue. |

---

Need a new sample? Add the JSON file alongside the other payloads and append a section
here with the same table-style summary so the catalogue stays complete.
