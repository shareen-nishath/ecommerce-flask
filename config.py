import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = 'shop_zone'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'shopzone.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
