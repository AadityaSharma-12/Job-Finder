from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from .services import search_jobs
from .models import LLMResult


def home_view(request):
    return render(request, 'jobs/home.html')


@login_required
def search_job_view(request):
    context = {}

    if request.method == 'POST':
        prompt = request.POST.get('prompt')

        if prompt:
            try:
                # Create search record
                llm_result = LLMResult.objects.create(
                    title="Job Search",
                    prompt=prompt,
                    status="processing",
                    owner=request.user
                )

                # Call new Ollama-based search
                jobs = search_jobs(prompt)

                # Save job results
                for job in jobs:
                    llm_result.job_listing_results.create(
                        title=job.get("title", ""),
                        job_url=job.get("link", ""),
                        job_type="",
                        level="",
                        summary="",
                        salary="",
                        posted="",
                        applicants=None
                    )

                llm_result.status = "ready"
                llm_result.save()

                context["result"] = llm_result
                context["job_listings"] = llm_result.job_listing_results.all()
                context["prompt"] = prompt

            except Exception as e:
                context["error"] = str(e)

    return render(request, "jobs/search.html", context)


@login_required
def results_list_view(request):
    results = LLMResult.objects.filter(owner=request.user).order_by("-id")

    results_data = []

    for result in results:
        results_data.append({
            "result": result,
            "job_listings": result.job_listing_results.all(),
        })

    return render(request, "jobs/results_list.html", {"results": results_data})