# Path extracts the originl filename without its extension.
from pathlib import Path

# LoginRequiredMixin redirectes anonymous users to LOGIN_URL in class-based views.
from django.contrib.auth.mixins import LoginRequiredMixin

# FileResponse streams a file as an HTTP response.
from django.http import FileResponse, Http404

# get_object_or_404 returns a resource or an HTTP 404 response; redirect sends the browser elsewhere.
from django.shortcuts import get_object_or_404, redirect

# TemplateView renders a template with optional extra context.
from django.views.generic import TemplateView

# generics provides ready-made API views; permissions controls access.
from rest_framework import generics, permissions

# ValidationError converts invalid client input into an HTTP 400 response.
from rest_framework.exceptions import ValidationError

# APIView provides explicit HTTP method handlers such as get().
from rest_framework.views import APIView

# The Request model is used to query the authenticated user's Requests.
from apps.requests.models import Request

# The serializer validates input and converts Request objects into API data.
from apps.requests.serializers import RequestSerializer

# The processing service transforms the input XLSX into to the analyzed output.
from apps.requests.services import (
    InvalidSpreadsheetError,
    create_processed_request,
)


# ListCreateAPIView handles GET for listing and POST for creation.
class RequestListCreateView(generics.ListCreateAPIView):
    # Use RequestSerializer for both input validation and response serialization.
    serializer_class = RequestSerializer

    # Require a valid authenticated user for both GET and POST.
    permission_classes = [permissions.IsAuthenticated]

    # ListCreateAPIView calls this method when handling a GET request.
    def get_queryset(self):

        # Return only Requests owned by the authenticated user.
        return Request.objects.filter(user=self.request.user)

    # ListCreateAPIView calls this hook after POST data is validated.
    def perform_create(self, serializer):
        # Convert spreadsheet contract errors into an API validation response.
        try:
            # The serializer returns this instance in the 201 response.
            serializer.instance = create_processed_request(
                user=self.request.user,
                input_file=serializer.validated_data["input_file"],
                criteria=serializer.validated_data["criteria"],
                sheet_name=serializer.validated_data["sheet_name"],
            )
        except InvalidSpreadsheetError as error:
            raise ValidationError({"input_file": [str(error)]}) from error


# This view streams a processed output file to its owner.
class RequestOutputDownloadView(APIView):
    # Reject clients without a valid authenticated user.
    permission_classes = [permissions.IsAuthenticated]

    # Handle GET /api/requests/<id>/download/.
    def get(self, request, request_id):

        # Filter by both ID and owner so users cannot access another user's file.
        publication_request = get_object_or_404(
            Request,
            id=request_id,
            user=request.user,
        )

        output_name = publication_request.output_file.name
        output_storage = publication_request.output_file.storage

        # The database path may remain after the retention command deletes the physical file.
        if not output_name or not output_storage.exists(output_name):
            raise Http404("The output file is no longer available.")

        # Open the stored output in binary read mode.
        output_file = publication_request.output_file.open("rb")

        # Stream the file and instruct the client to download it as an attachment.
        return FileResponse(
            output_file,
            as_attachment=True,
            filename=Path(publication_request.output_file.name).name,
        )


# Default criteria offered by the legacy LegalByte publication filter.
DEFAULT_CRITERIA = [
    "Ineditoriais",
    "Pregão eletrônico",
    "Exército",
    "Licitação",
    "Comando da Marinha",
    "Extrato de termo aditivo",
    "Ministério da Educação",
    "Comando do exército",
]


# This view renders the browser form for the publication filter.
class PublicationFilterView(LoginRequiredMixin, TemplateView):
    template_name = "publications/filter.html"
    extra_context = {"default_criteria": DEFAULT_CRITERIA}

    # TemplateView handles GET; this method handles the submitted form.
    def post(self, request):
        create_processed_request(
            user=request.user,
            input_file=request.FILES["input_file"],
            criteria=request.POST.getlist("criteria"),
            sheet_name=request.POST["sheet_name"],
        )
        # POST/Redirect/GET prevents a page refresh from processing the file again.
        return redirect("/requests/")
