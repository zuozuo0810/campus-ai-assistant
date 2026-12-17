from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.commmon.response import ResponseModel as Response

class BusinessException(Exception):
    """Base class for business exceptions."""
    def __init__(self, message: str, code: int = 500):
        self.message = message
        self.code = code
        super().__init__(message)

async def business_exception_handler(request:Request , exc: BusinessException):
    """Handle business exceptions and return a JSON response."""
    
    return JSONResponse(
        status_code=200,
        content=Response.error(code=exc.code, message=exc.message).dict()
    )

async def http_exception_handler(request:Request , exc: HTTPException):
    """HTTP exceptions and return a JSON response."""
    
    return JSONResponse(
        status_code=exc.status_code,
        content=Response.error(code=exc.status_code, message=exc.detail).dict()
    )

async def validation_exception_handler(request:Request , exc: RequestValidationError):
    """Handle validation exceptions and return a JSON response."""
    
    return JSONResponse(
        status_code=422,
        content=Response.error(code=422, message=str(exc)).dict()
    )

async def generic_exception_handler(request:Request , exc: Exception):
    """Handle generic exceptions and return a JSON response."""
    
    return JSONResponse(
        status_code=500,
        content=Response.error(code=500, message=str(exc)).dict()
    )