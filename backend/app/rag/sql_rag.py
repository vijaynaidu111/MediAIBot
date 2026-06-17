from operator import itemgetter

from langchain_classic.chains import create_sql_query_chain
from langchain_community.tools.sql_database.tool import QuerySQLDataBaseTool
from langchain_community.utilities import SQLDatabase
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_groq import ChatGroq

from app.config import settings


def get_db() -> SQLDatabase:
    """
    Wraps mediassist.db with LangChain's SQLDatabase utility.
    This gives the chain access to the schema (table names + columns)
    which is automatically injected into the SQL generation prompt.
    """
    return SQLDatabase.from_uri(f"sqlite:///{settings.DB_PATH}")


def build_sql_chain(db: SQLDatabase, llm: ChatGroq):
    """
    Wires 3 steps into a single LangChain Runnable:

    Step 1 — create_sql_query_chain:
        LLM reads the db schema + user question → generates a SQL query string

    Step 2 — QuerySQLDataBaseTool:
        Executes the SQL string against mediassist.db → returns raw result rows

    Step 3 — answer_prompt | llm:
        LLM receives question + SQL query + raw result → returns natural language answer
    """
    answer_prompt = PromptTemplate.from_template(
        """Given the following user question, the SQL query that was run,
and the SQL result, write a clear natural language answer.

Question : {question}
SQL Query: {query}
SQL Result: {result}

Answer: """
    )

    execute_query = QuerySQLDataBaseTool(db=db)
    write_query = create_sql_query_chain(llm, db)

    chain = (
        RunnablePassthrough.assign(query=write_query)          # Step 1: generate SQL
        .assign(result=itemgetter("query") | execute_query)    # Step 2: run SQL
        | answer_prompt                                         # Step 3: format prompt
        | llm                                                   # Step 3: LLM answers
        | StrOutputParser()                                     # extract plain string
    )

    return chain


def sql_rag_chain(question: str) -> str:
    """
    Plain Python function as required by the assignment.
    Initialises the LLM + DB, builds the chain, invokes it, returns the answer.
    Only called for billing_executive and admin roles.
    """
    llm = ChatGroq(
        model=settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0,
    )
    db = get_db()
    chain = build_sql_chain(db, llm)
    return chain.invoke({"question": question})
