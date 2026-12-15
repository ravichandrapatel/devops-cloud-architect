# Python coding standards — cheat sheet

Load from **python-standards**. Full rule text is the matching file in this directory.

## Error handling

```python
try:
    config = parse_config(path)
except ConfigParseError as exc:
    raise StartupError(f"Invalid configuration: {path}") from exc


def main() -> int:
    try:
        start_application()
    except StartupError:
        logger.exception("Application startup failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## Performance

```python
result = [x * 2 for x in items]
total = sum(x * x for x in range(1_000_000))
value = config.get("key", default_value)
valid_ids: set[int] = {1, 2, 3}
if item_id in valid_ids:
    ...
result = ",".join(values)
```

## Async

```python
results = await asyncio.gather(task1(), task2(), task3())

async with aiohttp.ClientSession() as session:
    async with session.get(url) as response:
        data = await response.json()

semaphore = asyncio.Semaphore(10)
async with semaphore:
    await do_work()
```

## Design

```python
class Service:
    def __init__(self, repository: Repository) -> None:
        self.repository = repository


def create_app(settings: Settings) -> Service:
    return Service(repository=PostgresRepository(settings.dsn))


class JsonFormat:
    def export(self, invoice: Invoice) -> str: ...


class Workable(Protocol):
    def work(self) -> None: ...


def process(data: Data | None) -> Result:
    if data is None:
        return Result.empty()
```

## Docs and validation

```python
def create_user(email: str, name: str) -> User:
    """Create a user account.

    Args:
        email: Unique email address for the account.
        name: Display name for the user.

    Returns:
        The created user.
    """
    return user_repository.create(email=email, name=name)


from pydantic import BaseModel, EmailStr, Field


class CreateUserRequest(BaseModel):
    email: EmailStr
    age: int = Field(ge=0, le=150)
```

## OOP

```python
@dataclass
class User:
    name: str
    email: str


class Repository(Protocol):
    def get(self, id: str) -> Entity: ...


@property
def full_name(self) -> str:
    return f"{self.first} {self.last}"
```
