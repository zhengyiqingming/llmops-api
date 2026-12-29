#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2026/3/31 17:46
@Author : 751363075@qq.com
@File : conftest.py
"""
import os
import datetime

import jwt
import pytest

from app.http.app import app as _app
from internal.extension.database_extension import db as _db
from sqlalchemy.orm import sessionmaker, scoped_session


@pytest.fixture
def app():
    """获取Flask应用并返回"""
    _app.config["TESTING"] = True
    return _app


@pytest.fixture
def client(app):
    """获取Flask应用的测试应用，并返回"""
    with app.test_client() as client:
        # 动态生成测试账号的访问令牌，避免硬编码token过期导致测试失败
        access_token = jwt.encode(
            {
                "sub": "d2c06181-11bd-45be-8b93-b0b9fc4448a2",
                "iss": "llmops",
                "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=2),
            },
            os.getenv("JWT_SECRET_KEY"),
            algorithm="HS256",
        )
        client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {access_token}"
        yield client


@pytest.fixture
def db(app):
    """创建一个临时的数据库会话，当测试结束的时候回滚整个事务，从而实现测试与数据实际隔离"""
    with app.app_context():
        # 1.获取数据库连接并创建事务
        connection = _db.engine.connect()
        transaction = connection.begin()

        # 2.创建一个临时数据库会话，并保存原始会话用于测试结束后恢复
        session_factory = sessionmaker(bind=connection)
        session = scoped_session(session_factory)
        original_session = _db.session
        _db.session = session

        try:
            # 3.抛出数据库实例
            yield _db
        finally:
            # 4.回退数据库并关闭连接，随后清除会话并恢复全局会话
            transaction.rollback()
            connection.close()
            session.remove()
            _db.session = original_session
