# OncePay – Idempotent Payment Gateway

OncePay is a payment gateway simulation designed to prevent duplicate transactions and handle payment failures through retry mechanisms.

The system uses idempotency keys to ensure that repeated payment requests do not create multiple transactions.

## Key Features

- **Idempotency:** Prevents duplicate payments when the same request is submitted multiple times.
- **Duplicate Request Handling:** Returns the existing transaction for repeated requests with the same key and payload.
- **Payload Validation:** Rejects requests that reuse an idempotency key with a different payload.
- **Payment Processing:** Simulates successful and failed payment transactions.
- **Retry Handling:** Allows failed payments to be retried.
- **Transaction Tracking:** Displays payment status, amount, attempts, and transaction details.
- **Audit Trail:** Records payment creation, processing, failure, retry, and success events.

## Technology Stack

- Backend: Python, FastAPI
- Database: PostgreSQL
- Caching / Request Coordination: Redis
- Frontend: Web-based dashboard
- Web Server: Nginx
- Containerization: Docker and Docker Compose

## How It Works

1. A user submits a payment request with an idempotency key.
2. The backend checks whether the key has already been used.
3. If the request is new, a payment transaction is created.
4. If the same request is submitted again, the existing transaction is returned.
5. If the same key is used with a different payload, the request is rejected.
6. Failed payments can be retried, and their attempts are recorded in the audit trail.

## Project Testing

The following scenarios were tested:

| Test Scenario | Observed Result |
|---|---|
| New payment request | HTTP 201 – Payment created |
| Repeated request | Existing payment returned |
| Same key with changed amount | HTTP 409 – Conflict |
| Simulated payment failure | FAILED |
| Payment retry | SUCCESS after second attempt |
| Audit trail | Payment events recorded |

## Running the Project Locally

### Prerequisites

- Docker Desktop
- Docker Compose
- Git

### Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Navigate into the project directory:

```bash
cd idempotent-payment-gateway
```

Create the environment file:

```bash
cp .env.example .env
```

Build and start the application:

```bash
docker compose up --build
```

### Access the Application

- Frontend: http://localhost:3000
- Backend API documentation: http://localhost:8000/docs

## Important Note

OncePay is an educational payment gateway simulation. It does not process real financial transactions or connect to actual banking networks.

## Future Improvements

- Automated backend testing
- Enhanced authentication and authorization
- Improved transaction monitoring
- Production-grade payment provider integration
- More comprehensive error handling and security testing

## Author

Developed as a software engineering project to demonstrate idempotent payment processing, transaction management, and retry handling.
