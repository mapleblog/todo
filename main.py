"""程序入口：接收浏览器请求，调用 db.py 读写数据，返回结果。"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import db

# 日志：带时间和级别输出到终端。阶段 7 排错靠它
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("todo")

# 页面文件的位置
INDEX_HTML = Path(__file__).resolve().parent / "static" / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """程序启动时先建表，再开始接收请求。"""
    db.init_db()
    logger.info("Database ready: %s", db.DB_PATH)
    yield


app = FastAPI(title="My Todo", lifespan=lifespan)


# ---------- 请求和响应的数据格式 ----------

class TodoCreate(BaseModel):
    """新增待办时，浏览器发来的数据。"""
    title: str = Field(min_length=1, max_length=200)


class TodoUpdate(BaseModel):
    """修改完成状态时，浏览器发来的数据。"""
    done: bool


class Todo(BaseModel):
    """返回给浏览器的一条待办。"""
    id: int
    title: str
    done: bool
    created_at: str


# ---------- 页面 ----------

@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """打开首页时，返回 static/index.html。"""
    return FileResponse(INDEX_HTML)


# ---------- 接口（API） ----------

@app.get("/api/todos", response_model=list[Todo])
def read_todos() -> list[dict]:
    """查全部待办。"""
    return db.list_todos()


@app.post("/api/todos", response_model=Todo, status_code=201)
def add_todo(item: TodoCreate) -> dict:
    """新增一条待办。成功返回 201 Created。"""
    title = item.title.strip()
    if not title:
        # 只有空格的标题不算有效内容
        raise HTTPException(status_code=422, detail="Title cannot be blank")
    todo = db.create_todo(title)
    logger.info("Created todo id=%s", todo["id"])
    return todo


@app.patch("/api/todos/{todo_id}", response_model=Todo)
def update_todo(todo_id: int, item: TodoUpdate) -> dict:
    """标记完成 / 取消完成。找不到返回 404。"""
    todo = db.set_done(todo_id, item.done)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    logger.info("Updated todo id=%s done=%s", todo_id, item.done)
    return todo


@app.delete("/api/todos/{todo_id}", status_code=204)
def remove_todo(todo_id: int) -> Response:
    """删除一条待办。成功返回 204（没有内容），找不到返回 404。"""
    if not db.delete_todo(todo_id):
        raise HTTPException(status_code=404, detail="Todo not found")
    logger.info("Deleted todo id=%s", todo_id)
    return Response(status_code=204)