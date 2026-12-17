from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer

class User(Base):
    __tablename__ = "users"
    __table_args__ = {"comment": "用户信息表"}
    username: Mapped[str] = mapped_column(String(20),  unique=True, comment="账号",nullable=False)
    password: Mapped[str] = mapped_column(String(255), comment="密码",nullable=False)
    name: Mapped[str] = mapped_column(String(20), comment="姓名",nullable=False)
    role: Mapped[str] = mapped_column(String(20), comment="角色:student-学生，admin-管理员,test-测试员,teacher-教师",nullable=False)
    email: Mapped[str | None] = mapped_column(String(50), comment="邮箱",nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), comment="手机号",nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(200), comment="头像",nullable=True)
    university: Mapped[str | None] = mapped_column(String(100), comment="大学",nullable=True)
    major: Mapped[str | None] = mapped_column(String(100), comment="专业",nullable=True)
    bio: Mapped[str | None] = mapped_column(String(500), comment="自我介绍",nullable=True)
    interests: Mapped[str | None] = mapped_column(String(300), comment="喜好",nullable=True)
    hobbies: Mapped[str | None] = mapped_column(String(300), comment="爱好",nullable=True)
    exp: Mapped[int] = mapped_column(comment="经验值", nullable=False, default=0)
    level: Mapped[int] = mapped_column(comment="等级", nullable=False, default=1)
    status: Mapped[int] = mapped_column(comment="状态:1-激活，0-未激活",nullable=False,default=1)

    