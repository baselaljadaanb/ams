from dataclasses import dataclass


@dataclass
class AdminLoginRequest:
    email: str
    password: str


@dataclass
class AdminLoginResponse:
    success: bool
    message: str
    redirect_url: str | None = None


@dataclass
class LeaderLoginRequest:
    pin: str


@dataclass
class LeaderLoginResponse:
    success: bool
    message: str
    redirect_url: str | None = None
