import logging
import time
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start = time.time()

        try:
            response = await call_next(request)
            elapsed = round((time.time() - start) * 1000, 2)
            logger.info(
                "[%s] %s %s → %s (%sms)",
                request_id, request.method, request.url.path,
                response.status_code, elapsed,
            )
            response.headers["X-Request-ID"] = request_id
            return response

        except ValueError as e:
            logger.warning("[%s] Validation error: %s", request_id, e)
            return JSONResponse(
                status_code=422,
                content={"error": "Validation error", "detail": str(e), "request_id": request_id},
            )
        except LookupError as e:
            logger.warning("[%s] Not found: %s", request_id, e)
            return JSONResponse(
                status_code=404,
                content={"error": "Not found", "detail": str(e), "request_id": request_id},
            )
        except Exception as e:
            logger.exception("[%s] Internal error: %s", request_id, e)
            return JSONResponse(
                status_code=500,
                content={"error": "Internal server error", "detail": str(e), "request_id": request_id},
            )
