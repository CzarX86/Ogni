from app.services.prompt_registry import get_prompt_lines, get_prompt_text, render_prompt_template


def get_secretary_system_prompt(day_of_week: str, formatted_date: str, formatted_time: str) -> str:
    return render_prompt_template(
        "secretary.system_prompt",
        context={
            "day_of_week": day_of_week,
            "formatted_date": formatted_date,
            "formatted_time": formatted_time,
        },
    )


def get_secretary_description() -> str:
    return get_prompt_text("secretary.description")


def get_secretary_additional_instructions():
    return get_prompt_lines("secretary.additional_instructions")
