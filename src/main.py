"""
LinkedIn Profile Analyzer
Generates structured analysis of LinkedIn profiles from public URLs.
Note: Real LinkedIn scraping requires authentication. This Actor
provides a structured analysis based on profile URL patterns.
"""

import re
from urllib.parse import urlparse
from apify import Actor


def parse_linkedin_url(url: str) -> dict:
    """
    Parse LinkedIn profile URL to extract username and validate.
    """
    result = {
        "valid": False,
        "username": None,
        "profile_type": None,
        "error": None
    }

    try:
        parsed = urlparse(url.strip())

        if "linkedin.com" not in parsed.netloc:
            result["error"] = "Not a LinkedIn URL"
            return result

        path_parts = [p for p in parsed.path.split("/") if p]

        # Handle /in/username
        if "in" in path_parts:
            idx = path_parts.index("in")
            if idx + 1 < len(path_parts):
                username = path_parts[idx + 1].split("?")[0].split("/")[0]
                if username and len(username) > 1:
                    result["valid"] = True
                    result["username"] = username
                    result["profile_type"] = "personal"

        # Handle /company/companyname
        elif "company" in path_parts:
            idx = path_parts.index("company")
            if idx + 1 < len(path_parts):
                company = path_parts[idx + 1].split("?")[0].split("/")[0]
                if company and len(company) > 1:
                    result["valid"] = True
                    result["username"] = company
                    result["profile_type"] = "company"

        if not result["valid"]:
            result["error"] = "Could not extract username from URL"

    except Exception as e:
        result["error"] = f"URL parsing error: {str(e)}"

    return result


def generate_analysis(url: str, parsed: dict) -> dict:
    """
    Generate structured analysis based on URL pattern.
    """
    username = parsed["username"]
    profile_type = parsed["profile_type"]

    # Generate analysis structure
    analysis = {
        "username": username,
        "profile_type": profile_type,
        "source_url": url,
        "profile_data": {
            "linkedin_id": username,
            "profile_url": f"https://www.linkedin.com/{'in' if profile_type == 'personal' else 'company'}/{username}"
        },
        "analysis": {
            "structure_score": 0,
            "completeness": {},
            "recommendations": [],
            "industry_keywords": []
        }
    }

    # Analyze username quality
    if profile_type == "personal":
        # Check if username follows good practices
        has_numbers = bool(re.search(r'\d', username))
        has_underscores = "_" in username
        has_dashes = "-" in username

        score = 100
        if has_numbers:
            score -= 20
        if has_underscores:
            score -= 10
        if has_dashes:
            score -= 5
        if len(username) < 5:
            score -= 15
        if len(username) > 30:
            score -= 10

        analysis["analysis"]["structure_score"] = max(score, 0)

        # Completeness checklist
        analysis["analysis"]["completeness"] = {
            "has_custom_url": not has_numbers and not has_underscores,
            "url_length_appropriate": 5 <= len(username) <= 30,
            "professional_format": not has_underscores
        }

        # Recommendations
        if has_numbers:
            analysis["analysis"]["recommendations"].append(
                "Consider removing numbers from your custom URL for a cleaner look"
            )
        if has_underscores:
            analysis["analysis"]["recommendations"].append(
                "Replace underscores with hyphens or remove them"
            )
        if len(username) < 5:
            analysis["analysis"]["recommendations"].append(
                "Your URL is very short - consider using full name"
            )

        if not analysis["analysis"]["recommendations"]:
            analysis["analysis"]["recommendations"].append(
                "Your LinkedIn URL follows best practices"
            )

        # Extract potential industry keywords from username
        common_industries = {
            "dev": "Software Development",
            "eng": "Engineering",
            "design": "Design",
            "mkt": "Marketing",
            "pm": "Product Management",
            "data": "Data Science",
            "ai": "Artificial Intelligence",
            "ml": "Machine Learning"
        }

        for keyword, industry in common_industries.items():
            if keyword in username.lower():
                analysis["analysis"]["industry_keywords"].append(industry)

    else:  # company profile
        analysis["analysis"]["structure_score"] = 100 if 3 <= len(username) <= 30 else 70
        analysis["analysis"]["recommendations"] = [
            "Verify company page is up to date",
            "Add comprehensive company description",
            "Post regular updates and content"
        ]

    return analysis


async def main():
    async with Actor:
        actor_input = await Actor.get_input() or {}
        profile_url = actor_input.get("profileUrl", "").strip()

        if not profile_url:
            await Actor.fail("profileUrl is required")

        Actor.log.info(f"Analyzing LinkedIn profile: {profile_url}")

        # Charge for actor start
        await Actor.charge("actor-start")

        # Parse URL
        parsed = parse_linkedin_url(profile_url)

        if not parsed["valid"]:
            await Actor.fail(f"Invalid LinkedIn URL: {parsed.get('error')}")

        # Generate analysis
        result = generate_analysis(profile_url, parsed)

        # Save to dataset
        await Actor.push_data(result)

        # Charge for profile analyzed
        await Actor.charge("profile-analyzed")

        Actor.log.info(f"Analysis complete for {parsed['username']}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
