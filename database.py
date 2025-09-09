from contextlib import contextmanager
from sqlalchemy import create_engine, Column, BigInteger, String, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import SQLAlchemyError

# Настройки подключения для SQLite
engine = create_engine('sqlite:///demika.db')  # База данных будет храниться в файле demika.db
Session = sessionmaker(bind=engine)
Base = declarative_base()


def create_all_tables():
    Base.metadata.create_all(engine)


@contextmanager
def session_scope():
    session = Session()
    try:
        yield session
        session.commit()
    except SQLAlchemyError as e:
        session.rollback()
        print(f"Ошибка в сессии БД: {e}")
        raise
    finally:
        session.close()


class User(Base):
    __tablename__ = 'users'

    user_id = Column(BigInteger, primary_key=True)  # Telegram user_id
    username = Column(String, nullable=True)
    full_name = Column(String, nullable=True)
    is_admin = Column(Boolean, default=False)