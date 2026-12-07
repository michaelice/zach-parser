from pydantic import BaseModel, Field
from typing import Any


class Response(BaseModel):
    code: int = Field(description="Result code", default=200)
    status: str = Field(description="Status", default="success")
    message: Any = Field(description="Message", default="core is running")


class ResponseCallback(BaseModel):
    code: int = Field(description="Result code", default=200)
    status: str = Field(description="Status", default="success")
    message: Any = Field(description="Message", default="core is running")
    data: str = Field(description="Result location", default="data content")


def success2resp(res):
    resp = Response(code=200,
                    status="success",
                    message=str(res))
    return resp


def exception2resp(ex):
    resp = Response(code=500,
                    status="server internal error",
                    message=str(ex))
    return resp


def fail2resp(ex):
    resp = Response(code=200,
                    status="fail",
                    message=str(ex))

    return resp


def success2callback(message, data=""):
    resp = ResponseCallback(code=200,
                            status="success",
                            message=message,
                            data=data)
    return resp


def fail2callback(message, data=""):
    resp = ResponseCallback(code=500,
                            status="fail",
                            message=message,
                            data=data)
    return resp


def exception2callback(message, data=""):
    resp = ResponseCallback(code=500,
                            status="error",
                            message=message,
                            data=data)
    return resp


def running2callback(message, data=""):
    resp = ResponseCallback(code=300,
                            status="in_progress",
                            message=message,
                            data=data)
    return resp


def notask2callback(message, data=""):
    resp = ResponseCallback(code=400,
                            status="error",
                            message=message,
                            data=data)
    return resp


def null2callback(message, data=""):
    resp = ResponseCallback(code=404,
                            status="error",
                            message=message,
                            data=data)
    return resp


def terminate2callback(message, data=""):
    resp = ResponseCallback(code=501,
                            status="error",
                            message=message,
                            data=data)
    return resp
