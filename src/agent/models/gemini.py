"""Gemini/Gemma LLM provider configuration."""

from typing import Any, Dict
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.runnables import RunnableLambda


def build_gemini_llm(api_key: str, model: str) -> ChatGoogleGenerativeAI:
    """Build a Gemini/Gemma LLM instance.
    
    Args:
        api_key: Google AI Studio API key
        model: Model name to use
        
    Returns:
        ChatGoogleGenerativeAI instance
    """
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=api_key,
        temperature=0.2,
        max_retries=1,
    )


def build_gemini_chain(
    api_key: str,
    primary_model: str,
    make_chain_fn,
) -> RunnableLambda:
    """Build a Gemini chain without fallback - uses only the configured model.
    
    Args:
        api_key: Google AI Studio API key
        primary_model: Primary model to use
        make_chain_fn: Function to build chain from LLM instance
        
    Returns:
        RunnableLambda that invokes the single configured model
    """
    llm = build_gemini_llm(api_key, primary_model)
    chain = make_chain_fn(llm)
    
    def safe_invoke(input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke the configured Gemini model only."""
        try:
            result = chain.invoke(input_data)
            if result and "_error" not in result:
                result["_model_used"] = primary_model
                return result
            else:
                return {
                    "_error": f"{primary_model}: Got error or empty result",
                }
        except Exception as exc:
            return {
                "_error": f"{primary_model}: {type(exc).__name__}: {str(exc)}",
            }
    
    return RunnableLambda(safe_invoke)
