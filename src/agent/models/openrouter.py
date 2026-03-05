"""OpenRouter LLM provider configuration."""

from typing import Any, Dict, Optional
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableLambda


def build_openrouter_llm(
    api_key: str,
    model: str,
    headers: Optional[Dict[str, str]] = None,
) -> ChatOpenAI:
    """Build an OpenRouter LLM instance.
    
    Args:
        api_key: OpenRouter API key
        model: Model name to use
        headers: Optional HTTP headers (HTTP-Referer, X-Title)
        
    Returns:
        ChatOpenAI instance configured for OpenRouter
    """
    return ChatOpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        model=model,
        temperature=0.2,
        default_headers=headers,
        max_retries=1,
    )


def build_headers(http_referer: Optional[str] = None, app_name: Optional[str] = None) -> Optional[Dict[str, str]]:
    """Build OpenRouter HTTP headers.
    
    Args:
        http_referer: Optional HTTP-Referer header
        app_name: Optional X-Title header
        
    Returns:
        Dict of headers if any are provided, None otherwise
    """
    headers = {}
    if http_referer:
        headers["HTTP-Referer"] = http_referer
    if app_name:
        headers["X-Title"] = app_name
    return headers if headers else None


def build_openrouter_chain(
    api_key: str,
    primary_model: str,
    make_chain_fn,
    http_referer: Optional[str] = None,
    app_name: Optional[str] = None,
) -> RunnableLambda:
    """Build an OpenRouter chain without fallback - uses only the configured model.
    
    Args:
        api_key: OpenRouter API key
        primary_model: Primary model to use
        make_chain_fn: Function to build chain from LLM instance
        http_referer: Optional HTTP-Referer header
        app_name: Optional X-Title header
        
    Returns:
        RunnableLambda that invokes the single configured model
    """
    headers = build_headers(http_referer, app_name)
    llm = build_openrouter_llm(api_key, primary_model, headers)
    chain = make_chain_fn(llm)
    
    def safe_invoke(input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke the configured OpenRouter model only."""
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
