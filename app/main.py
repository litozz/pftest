import uuid

import ollama
from agent import PFAgent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import MemorySaver

if __name__ == "__main__":
    model_name = ollama.list()['models'][0].model
    print(f"Model name: {model_name}")
    llm = init_chat_model(f"ollama:{model_name}", temperature=0)
    memory = MemorySaver()

    prompt = """You are a smart research assistant for an ecommerce. \
    search the most fitting products from a catalog based on client preferences. \
    Your functions are:
    * Search for specific products into a catalog based on user's preferences.
    * Sort products bu quantitative (price, popularity, rating...) and qualitative values (brand).
    * Comparing the products returned to the user according to their instructions.
    * Give recommendations based on the user's preferences.
    You have different specific tools to do that.
    """

    thread = {"configurable": {"thread_id": str(uuid.uuid4())}}
    abot = PFAgent(llm, memory, system=prompt)

    try:
        for event in abot.graph.stream({"messages": []}, thread):
            for v in event.values():
                for message in v['messages']:
                    mtype = message.type
                    content = message.content
                    if (mtype.casefold() in ['ai']) and content:
                        print(f"[{mtype}] {content}")
    except TypeError:
        # There is an error due to state schema in END node that requires further investigation
        pass
