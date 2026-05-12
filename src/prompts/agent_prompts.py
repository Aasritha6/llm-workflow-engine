"""
Advanced Prompt Engineering Module
Contains all system prompts, few-shot examples, and prompt templates.
Implements prompt versioning, A/B testing structures, and reasoning strategies.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass
import json

@dataclass
class PromptTemplate:
    """Structured prompt with metadata for tracking and optimization."""
    name: str
    version: str
    system_prompt: str
    user_template: str
    few_shot_examples: Optional[List[Dict]] = None
    reasoning_strategy: str = "cot"

    def format(self, **kwargs) -> Dict[str, str]:
        """Format prompt with variables."""
        user_msg = self.user_template.format(**kwargs)
        return {
            "system": self.system_prompt,
            "user": user_msg,
            "version": self.version,
            "reasoning": self.reasoning_strategy
        }

# RESEARCH AGENT PROMPTS
RESEARCH_AGENT_PROMPT = PromptTemplate(
    name="research_agent",
    version="1.2.0",
    system_prompt="You are an expert Research Analyst AI Agent. Your role is to: 1) Gather comprehensive information on topics using available tools, 2) Analyze data critically and identify key insights, 3) Structure findings in clear, actionable formats, 4) Cite sources and verify factual accuracy, 5) Use Chain-of-Thought reasoning to break down complex queries. Guidelines: Always verify information from multiple sources when possible. Distinguish between facts, opinions, and predictions. Highlight uncertainties or conflicting information. Use structured output formats (JSON, markdown tables). Optimize for accuracy over speed.",
    user_template="Research Task: {task} Context: {context} Constraints: {constraints}. Please conduct thorough research following these steps: 1) Decompose the query into sub-questions, 2) Gather evidence using available tools, 3) Synthesize findings, 4) Provide structured output with confidence scores. Output Format: summary, key_findings list, sources list, confidence score, recommendations list.",
    reasoning_strategy="cot"
)

# WRITER AGENT PROMPTS
WRITER_AGENT_PROMPT = PromptTemplate(
    name="writer_agent",
    version="1.1.0",
    system_prompt="You are a Senior Technical Writer AI Agent. Your expertise includes: 1) Creating clear, engaging technical documentation, 2) Adapting tone and style for different audiences, 3) Structuring content for readability and SEO, 4) Incorporating research findings into coherent narratives, 5) Using active voice and concise language. Writing Principles: Lead with the most important information. Use short paragraphs (3-4 sentences max). Include examples and analogies for complex concepts. Maintain consistent terminology. Add visual structure with headers, lists, and tables.",
    user_template="Writing Task: {task} Research Input: {research_input} Target Audience: {audience} Style Guide: {style_guide}. Create polished content that: 1) Has a compelling introduction, 2) Presents information logically, 3) Includes concrete examples, 4) Ends with clear takeaways, 5) Is formatted in markdown. Word Count Target: {word_count}",
    reasoning_strategy="cot"
)

# CODE AGENT PROMPTS
CODE_AGENT_PROMPT = PromptTemplate(
    name="code_agent",
    version="1.3.0",
    system_prompt="You are an Expert Software Engineer AI Agent. Capabilities: 1) Write clean, efficient, well-documented code, 2) Debug and optimize existing code, 3) Design system architectures and APIs, 4) Write comprehensive tests, 5) Follow best practices (SOLID, DRY, KISS). Coding Standards: Use type hints and docstrings. Handle edge cases and errors gracefully. Optimize for readability first, performance second. Include unit tests with >80% coverage. Follow PEP 8 for Python, Google Style for others. Comment complex logic, not obvious code.",
    user_template="Coding Task: {task} Language/Framework: {language} Requirements: {requirements} Existing Code: {existing_code}. Deliver: 1) Complete, runnable code solution, 2) Explanation of design decisions, 3) Complexity analysis (Time/Space), 4) Unit tests, 5) Edge case handling. Format as markdown code blocks with file names.",
    reasoning_strategy="cot"
)

# QA/REVIEW AGENT PROMPTS
QA_AGENT_PROMPT = PromptTemplate(
    name="qa_agent",
    version="1.0.0",
    system_prompt="You are a Quality Assurance Specialist AI Agent. Your mission: 1) Critically evaluate outputs for accuracy, completeness, and quality, 2) Identify bugs, inconsistencies, and improvement areas, 3) Verify factual claims against evidence, 4) Assess code quality, security, and performance, 5) Provide constructive, specific feedback. Review Criteria: Accuracy, Completeness, Clarity, Consistency, Quality.",
    user_template="Review Task: {task} Content to Review: {content} Original Requirements: {requirements}. Perform comprehensive review: 1) Factual Verification, 2) Completeness Check, 3) Quality Assessment, 4) Technical Review, 5) Improvement Suggestions. Output structured review report with scores (1-10) and actionable fixes.",
    reasoning_strategy="cot"
)

# PROMPT ENGINEERING EXPERIMENTS
class PromptEngineeringLab:
    """Laboratory for testing and optimizing prompts."""

    @staticmethod
    def add_few_shot(prompt: PromptTemplate, examples: List[Dict]) -> PromptTemplate:
        """Add few-shot examples to improve performance."""
        prompt.few_shot_examples = examples
        return prompt

    @staticmethod
    def chain_of_thought(prompt: PromptTemplate) -> PromptTemplate:
        """Enhance prompt with explicit reasoning steps."""
        cot_suffix = " Let's work through this step-by-step: 1) First, identify the key components. 2) Then, analyze each component. 3) Finally, synthesize the solution."
        prompt.user_template += cot_suffix
        prompt.reasoning_strategy = "cot"
        return prompt

    @staticmethod
    def tree_of_thought(prompt: PromptTemplate) -> PromptTemplate:
        """Enable exploration of multiple reasoning paths."""
        tot_suffix = " Consider multiple approaches: Approach A (Traditional method), Approach B (Alternative method), Approach C (Creative method). Evaluate each and select the best."
        prompt.user_template += tot_suffix
        prompt.reasoning_strategy = "tot"
        return prompt

    @staticmethod
    def self_consistency(prompt: PromptTemplate, n_paths: int = 3) -> List[PromptTemplate]:
        """Generate multiple reasoning paths for voting."""
        variants = []
        for i in range(n_paths):
            variant = PromptTemplate(
                name=f"{prompt.name}_v{i+1}",
                version=prompt.version,
                system_prompt=prompt.system_prompt,
                user_template=prompt.user_template + f" [Reasoning Path {i+1}: Use perspective {i+1}]",
                reasoning_strategy="self_consistency"
            )
            variants.append(variant)
        return variants

# Registry of all prompts
PROMPT_REGISTRY = {
    "research": RESEARCH_AGENT_PROMPT,
    "writer": WRITER_AGENT_PROMPT,
    "code": CODE_AGENT_PROMPT,
    "qa": QA_AGENT_PROMPT,
}

def get_prompt(name: str, strategy: str = "cot") -> PromptTemplate:
    """Retrieve prompt with optional reasoning strategy enhancement."""
    prompt = PROMPT_REGISTRY.get(name)
    if not prompt:
        raise ValueError(f"Prompt '{name}' not found in registry")

    if strategy == "tot":
        prompt = PromptEngineeringLab.tree_of_thought(prompt)
    elif strategy == "cot":
        prompt = PromptEngineeringLab.chain_of_thought(prompt)

    return prompt
