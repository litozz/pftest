import json
from typing import Annotated, TypedDict

import numpy as np
import pandas as pd
from langchain.tools import tool
from langchain_core.messages import (AIMessage, AnyMessage, HumanMessage,
                                     SystemMessage, ToolMessage)
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import InjectedState
from sentence_transformers import SentenceTransformer, util


class PFAgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    catalog: pd.DataFrame
    embedding_model: SentenceTransformer
    corpus_embeddings: np.array
    relevant_items: pd.DataFrame


class PFAgentTools:
    @tool("semantic_search", description="This tool return a list of products from the catalog fitting the user preferences, given a user query.")
    def semantic_search(query: str, state: Annotated[PFAgentState, InjectedState]):
        embedding_model = state['embedding_model']
        corpus_embeddings = state['corpus_embeddings']
        catalog = state['catalog']
    
        
        query_embeddings = embedding_model.encode([query], convert_to_tensor=True, show_progress_bar=False)
        query_embeddings = util.normalize_embeddings(query_embeddings)
        hits = util.semantic_search(query_embeddings, corpus_embeddings, top_k=3, score_function=util.dot_score)
        relevant_items_df = catalog.loc[[rid['corpus_id'] for rid in hits[0]]]
        relevant_items = [row.to_dict() for _, row in relevant_items_df.iterrows()]
        
        return {
            'modify_state': True,
            'state': {'relevant_items': relevant_items_df},
            'tool_response': json.dumps(relevant_items)
        }
        
    def get_tools(self):
        return [self.semantic_search]
        
    
class PFAgent:
    def __init__(self, model, checkpointer, system=""):
        self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        self.catalog = pd.read_excel('app/data/Modified_Online_Retail.xlsx')
        self.corpus = self.catalog['ProductName'].str.cat(self.catalog['ProductDescription'], sep='')
        print("Calculating catalog embeddings...")
        self.corpus_embeddings = self.embedding_model.encode(self.corpus, convert_to_tensor=True, show_progress_bar=True)
        self.corpus_embeddings = util.normalize_embeddings(self.corpus_embeddings)
        self.system = system
        
        graph = StateGraph(PFAgentState)
        
        graph.add_node("greet", self.greet)
        graph.add_node("llm", self.call_llm)
        graph.add_node("tool", self.tool_calling)
        graph.add_node("reroute", self.reroute)
        graph.add_node("get_user_message", self.get_user_message)
        
        graph.add_edge("greet", "get_user_message")
        
        graph.add_conditional_edges(
            "get_user_message",
            self.want_exit,
            {
                True: END,
                False: "llm"
            }
        )
        graph.add_edge("tool", "llm")
        
        graph.add_conditional_edges(
            "llm",
            self.exists_action,
            {
                True: "tool",
                False: "reroute"
            }
        )
        graph.add_edge("tool", "llm")
        
        graph.add_edge("reroute", "get_user_message")
        
        graph.set_entry_point("greet")
        
        self.graph = graph.compile(checkpointer=checkpointer)
        
        tools = PFAgentTools().get_tools()
        self.tools = {t.name: t for t in tools}
        self.model = model.bind_tools(tools)
        
    def call_llm(self, state: PFAgentState):
        messages = self.collect_messages(state)
        message = self.model.invoke(messages)
        return {'messages': [message]}

    def tool_calling(self, state: PFAgentState):
        tool_calls = state['messages'][-1].tool_calls
        results = []
        state_to_return = {}
        for t in tool_calls:
            if not t['name'] in self.tools:
                result = "bad tool name, retry"  # instruct LLM to retry if bad
            else:
                t['args']['state'] = state
                result = self.tools[t['name']].invoke(t['args'])
                modify_state = result['modify_state']
                if modify_state:
                    state_to_return = {**state_to_return, **result['state']}
            results.append(ToolMessage(tool_call_id=t['id'], name=t['name'], content=result['tool_response']))
        state_to_return['messages'] = results
        return state_to_return
        
    def greet(self, state: PFAgentState):
        message = AIMessage("Hello! Welcome to PromoFarma. How can assist you today? Type /bye to exit.")
        return {
            'messages': [message],
            'catalog': self.catalog,
            'embedding_model': self.embedding_model,
            'corpus_embeddings': self.corpus_embeddings,
            'relevant_items': pd.DataFrame(),
            'summary': ''
        }
        
    def get_user_message(self, state: PFAgentState):
        message = input("[human] ")
        message = HumanMessage(message)
        return {
            'messages': [message]
        }

    def reroute(self, state: PFAgentState):
        message = AIMessage("Ok, let me know how else can I assist you.")
        return {
            'messages': [message]
        }

    # Other useful methods
    def collect_messages(self, state: PFAgentState, start_node: bool=False):
        messages = []
        if not start_node:
            messages=[m for m in state['messages'] if m.content]
        if self.system:
            messages = [SystemMessage(content=self.system)] + messages
        return messages
    
    def want_exit(self, state: PFAgentState):
        last_message = state['messages'][-1].content
        return bool('/bye' in last_message.casefold())

    def exists_action(self, state: PFAgentState):
        result = state['messages'][-1]
        return len(result.tool_calls) > 0
