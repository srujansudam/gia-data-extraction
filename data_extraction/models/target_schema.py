from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, ForeignKey, Enum, Boolean, Index, Table
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
import enum
from datetime import datetime
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.sqlite import JSON  # Import JSON type for SQLite


Base = declarative_base()

# Association table for many-to-many relationship between Trigger and TransactionData
class TriggerTransactionAssociation(Base):
    __tablename__ = 'trigger_transaction_association'
    trigger_id = Column(Integer, ForeignKey('triggers.id'), primary_key=True)
    transaction_id = Column(Integer, ForeignKey('transaction_data.id'), primary_key=True)

class TriggerUserAssociation(Base):
    __tablename__ = 'trigger_user_association'
    trigger_id = Column(Integer, ForeignKey('triggers.id'), primary_key=True)
    user_id  = Column(Integer, ForeignKey('users.id'), primary_key=True)
    reason = Column(Text, nullable=True)


class AccountData(Base):
    __tablename__ = 'account_data'
    id = Column(Integer, primary_key=True, autoincrement=True)
    account_number = Column(String, nullable=False, unique=True, index=True)
    account_currency = Column(String, nullable=True)
    acc_designation = Column(String, nullable=True)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=True, index=True)
    customer = relationship("CustomerData", back_populates="accounts")
    transactions = relationship("TransactionData", back_populates="account")
    dormant_accounts = relationship("DormantAccount", back_populates="account")
    

    def to_dict(self):
        return {
            'id': self.id,
            'account_number': self.account_number,
            'account_currency': self.account_currency,
            'acc_designation': self.acc_designation,
            'customer_code': self.customer_code,
        }

class DormantAccount(Base):
    __tablename__ = 'dormant_account'
    id = Column(Integer, primary_key=True, autoincrement=True)
    account_number = Column(String, ForeignKey('account_data.account_number'), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True, default=lambda: datetime.now().replace(microsecond=0))
    dormant = Column(Boolean, nullable=True, default=False)
    account = relationship("AccountData", back_populates="dormant_accounts")

class CustomerData(Base):
    __tablename__ = 'customer_data'
    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_code = Column(String, nullable=True, unique=True, index=True)
    phone_number = Column(String, nullable=True)
    creation_date = Column(DateTime, nullable=True)
    identification_number = Column(String, nullable=True)
    customer_name = Column(String, nullable=True)
    customer_address = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    accounts = relationship("AccountData", back_populates="customer")
    deceased_date = Column(DateTime, nullable=True, default=None)
    dormant = Column(Boolean, nullable=True, default=False)

    def to_dict(self):
        return {
            'id': self.id,
            'customer_code': self.customer_code,
            'age': self.age,
            'accounts': [account.to_dict() for account in self.accounts]
        }

class ThirdPartyAccess(Base):
    __tablename__ = 'third_party_access'
    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=False, index=True)
    account_code = Column(String, ForeignKey('account_data.account_number'), nullable=False, index=True)
    __table_args__ = (
        UniqueConstraint('customer_code', 'account_code', name='uix_third_party_customer_account'),
    )
 

class AllowedThirdParty(Base):
    __tablename__ = 'allowed_third_party'
    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=False, index=True)
    account_code = Column(String, ForeignKey('account_data.account_number'), nullable=False, index=True)
    reason = Column(String, nullable=True)
    __table_args__ = (
        UniqueConstraint('customer_code', 'account_code', name='uix_allowed_third_party_customer_account'),
    )

class RelatedParties(Base):
    __tablename__ = 'related_parties'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_code = Column(String, ForeignKey('users.user_code'), nullable=False, index=True)
    customer_code = Column(String, nullable=False, index=True)
    user = relationship("User", back_populates="related_parties")

    def to_dict(self):
        return {
            'id': self.id,
            'user_code': self.user_code,
            'customer_code': self.customer_code
        }

class TransactionData(Base):
    __tablename__ = 'transaction_data'
    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_serial_number = Column(String, nullable=True, index=True)
    first_loan_drawdown_date = Column(DateTime, nullable=True)
    transaction_reference = Column(String, nullable=True, index=True)
    channel_lvl_4 = Column(String, nullable=True)
    transaction_date_time = Column(DateTime, nullable=True, index=True)
    cheque_number = Column(String, nullable=True)
    detailed_statement_description = Column(Text, nullable=True)
    user_code = Column(String, ForeignKey('users.user_code'), nullable=True, index=True)
    amount = Column(Float, nullable=True)
    transaction_code_description = Column(String, nullable=True)
    transaction_product_description = Column(String, nullable=True)
    account_number = Column(String, ForeignKey('account_data.account_number'), nullable=True)
    initiator_id = Column(String, nullable=True)
    statement_description = Column(Text, nullable=True)
    account = relationship("AccountData", back_populates="transactions")
    user = relationship("User", back_populates="transactions")

    def formatted_amount(self):
        return f"{self.amount:,.2f}"

    def to_dict(self):
        return {
            'id': self.id,
            'transaction_serial_number': self.transaction_serial_number,
            'channel_lvl_4': self.channel_lvl_4,
            'transaction_date_time': self.transaction_date_time,
            'cheque_number': self.cheque_number,
            'detailed_statement_description': self.detailed_statement_description,
            'user_code': self.user_code,
            'amount': self.amount,
            'transaction_code_description': self.transaction_code_description,
            'transaction_product_description': self.transaction_product_description,
            'account_number': self.account_number,
            'account': self.account.to_dict() if self.account else None,
            'customer_code': self.customer_code,
            'customer': self.customer.to_dict() if self.customer else None,
            'user': self.user.user_code if self.user else None,
            'initiator_id': self.initiator_id
        }
    
class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_code = Column(String, nullable=False, unique=True, index=True)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=True, index=True)
    id_card_number = Column(String, nullable=True)
    account_number = Column(String, ForeignKey('account_data.account_number'), nullable=True)
    departure_date = Column(DateTime, nullable=True)
    departure_details = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    related_parties = relationship("RelatedParties", back_populates="user")
    transactions = relationship("TransactionData", back_populates="user")


class CreditCards(Base):
    __tablename__ = 'credit_cards'
    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_reference = Column(String, nullable=False, unique=True, index=True)
    user_code  = Column(String, ForeignKey('users.user_code'), nullable=False, index=True)
    date = Column(DateTime, nullable=False)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=True, index=True)
    branch_code = Column(Integer, nullable=True)
    amount = Column(Float, nullable=True)
    credit_card_number = Column(String, nullable=True)

class Loan(Base):
    __tablename__ = 'loans'
    id = Column(Integer, primary_key=True, autoincrement=True)
    account_number = Column(String, ForeignKey('account_data.account_number'), unique=True, nullable=False, index=True)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=False, index=True)
    product_lvl_6 = Column(String, nullable=True)
    product_lvl_7 = Column(String, nullable=True)

class Trigger(Base):
    class StatusEnum(enum.Enum):
        Not_Reviewed = "Not Reviewed"
        Requires_Validation = "Requires Validation"
        Requires_Investigation = "Requires Investigation"
        Reviewed_Without_Issues = "Reviewed Without Issues"
        Escalated = "Escalated"

    class VoucherStatusEnum(enum.Enum):  # Enum for voucher status
        None_ = "None"
        Request_Sent = "Request Sent"
        Received = "Received"
    
    __tablename__ = 'triggers'
    id = Column(Integer, primary_key=True, autoincrement=True)
    scenario_id = Column(Integer, ForeignKey('scenario.id'), nullable=False)
    investigator = Column(String, nullable=True, default="")
    status = Column(Enum(StatusEnum), nullable=False, default=StatusEnum.Not_Reviewed, index=True)
    voucher_status = Column(Enum(VoucherStatusEnum), nullable=False, default=VoucherStatusEnum.None_, index=True)  # New column
    comments = Column(Text, nullable=True)
    scenario = relationship("Scenario", back_populates="triggers")
    change_logs = relationship("TriggerChangeLog", back_populates="trigger")

class TriggerChangeLog(Base):
    __tablename__ = 'trigger_change_log'
    id = Column(Integer, primary_key=True, autoincrement=True)
    trigger_id = Column(Integer, ForeignKey('triggers.id'), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, default=lambda: datetime.now().replace(microsecond=0))
    changes = Column(JSON, nullable=False)
    trigger = relationship("Trigger", back_populates="change_logs")

    def to_dict(self):
        return {
            'id': self.id,
            'trigger_id': self.trigger_id,
            'timestamp': self.timestamp,
            'changes': self.changes
        }

class Log(Base):
    __tablename__ = 'logs'
    id = Column(Integer, primary_key=True, autoincrement=True)
    date_time = Column(DateTime, nullable=False, index=True)
    level = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    username = Column(String, nullable=True)  #Added on 10.05.2026 for SSO logging


    @staticmethod
    def add_log(session, level, message, username=None):  #Changed on 10.05.2026 for SSO logging-start
        log_entry = Log(date_time=datetime.now(), level=level, message=message, username=username)#Changed on 10.05.2026 for SSO logging-end
        session.add(log_entry)
        session.commit()
        added_log = session.query(Log).filter_by(id=log_entry.id).first()

class Scenario(Base):
    class TriggerTypeEnum(enum.Enum):
        USERS = "USERS"
        TRANSACTIONS = "TRANSACTIONS"
    __tablename__ = 'scenario'
    id = Column(Integer, primary_key=True, autoincrement=True)
    scenario_encoded = Column(String, nullable=False, unique=True, index=True)
    scenario_name = Column(String, nullable=False)
    scenario_description = Column(Text, nullable=False)
    parameters = Column(Text, nullable=False)
    trigger_type = Column(Enum(TriggerTypeEnum), nullable=True)
    triggers = relationship("Trigger", back_populates="scenario")

class ExchangeRate(Base):
    __tablename__ = 'exchange_rate'
    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, unique=True, nullable=False)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=False, index=True)
    base_currency = Column(String, nullable=False)
    transaction_type = Column(Enum("buy", "sell", name="transaction_type"), nullable=False)
    branch = Column(String, nullable=True)
    amount = Column(Float, nullable=False)
    transaction_currency = Column(String, nullable=False)
    exchange_rate = Column(Float, nullable=False)
    middle_rate = Column(Float, nullable=True)
    transaction_date = Column(DateTime, nullable=False, default=lambda: datetime.now().replace(microsecond=0))

    def to_dict(self):
        return {
            'id': self.id,
            'base_currency': self.base_currency,
            'transaction_type': self.transaction_type,
            'branch': self.branch,
            'amount': self.amount,
            'transaction_currency': self.transaction_currency,
            'exchange_rate': self.exchange_rate,
            'middle_rate': self.middle_rate,
            'transaction_date': self.transaction_date
        }

class Enquiry(Base):
    __tablename__ = 'enquiry'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_code = Column(String, ForeignKey('users.user_code'), nullable=False, index=True)
    function_id = Column(String, nullable=False, index=True)
    start_time = Column(DateTime, nullable=False, default=lambda: datetime.now().replace(microsecond=0))
    action_time = Column(DateTime, nullable=False, default=lambda: datetime.now().replace(microsecond=0))
    terminal_id = Column(String, nullable=True)
    branch_code = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    action = Column(String, nullable=False)
    pkvals = Column(Text, nullable=True)
    breadcrumbs = Column(Text, nullable=True)
    error_msg = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint('user_code', 'function_id', 'start_time', 'terminal_id', 'action', name='uix_enquiry_unique_combination'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'user_code': self.user_code,
            'function_id': self.function_id,
            'start_time': self.start_time,
            'action_time': self.action_time,
            'terminal_id': self.terminal_id,
            'branch_code': self.branch_code,
            'description': self.description,
            'action': self.action,
            'pkvals': self.pkvals,
            'breadcrumbs': self.breadcrumbs,
            'error_msg': self.error_msg
        }

class EOMBookBalance(Base):
    __tablename__ = 'eom_book_balance'
    id = Column(Integer, primary_key=True, autoincrement=True)
    eom_date = Column(DateTime, nullable=False, default=lambda: datetime.now().replace(microsecond=0))
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=False, index=True)
    account_number = Column(String, ForeignKey('account_data.account_number'), nullable=False, index=True)
    product_lvl_7 = Column(String, nullable=True)
    book_balance = Column(Float, nullable=False)

    __table_args__ = (
        UniqueConstraint('eom_date', 'account_number', name='uix_date_account_number'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'eom_date': self.date,
            'customer_code': self.customer_code,
            'account_number': self.account_number,
            'product_lvl_7': self.product_lvl_7,
            'book_balance': self.book_balance
        }

class OfficeAccounts(Base):
    __tablename__ = 'office_accounts'
    id = Column(Integer, primary_key=True, autoincrement=True)
    office_account_number = Column(String, nullable=False, unique=True, index=True)
    customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=True, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'office_account_number': self.office_account_number,
            'customer_code': self.customer_code
        }
    
class LegalRulings(Base):
    __tablename__ = 'legal_rulings'
    id = Column(Integer, primary_key=True, autoincrement=True)
    deceased_customer_code = Column(String, ForeignKey('customer_data.customer_code'), nullable=False, index=True)
    deceased_account_number = Column(String, ForeignKey('account_data.account_number'), nullable=False, index=True)
    ruling_holder_ID = Column(String, ForeignKey('customer_data.customer_code'), nullable=False, index=True)

    # relationships (optional helpers)
    deceased_customer = relationship("CustomerData", foreign_keys=[deceased_customer_code], backref='legal_rulings_as_deceased')
    ruling_holder = relationship("CustomerData", foreign_keys=[ruling_holder_ID], backref='legal_rulings_as_holder')
    account = relationship("AccountData", foreign_keys=[deceased_account_number])

    def to_dict(self):
        return {
            'id': self.id,
            'deceased_customer_code': self.deceased_customer_code,
            'deceased_account_number': self.deceased_account_number,
            'ruling_holder_ID': self.ruling_holder_ID
        }

class DatabaseHandler:
    def __init__(self, db_path='audit.db'):
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()
    
    @property
    def db_session(self):
        return self.session

    def close_session(self):
        self.session.close()
    
    @property
    def db_engine(self):
        return self.engine

if __name__ == "__main__":
    db_handler = DatabaseHandler()
    session = db_handler.db_session