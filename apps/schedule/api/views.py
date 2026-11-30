from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .serializers import (
    BookedSessionSerializer,
    CalendarAvailabilitySerializer,
    ScheduleSerializer,
    TutorClassBookingSerializer,
    TutorScheduleUpdateSerializer,
)
from apps.schedule.service import ScheduleService


class TutorCalendarView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tutor, availability, booked_classes = ScheduleService.get_tutor_calendar()
        return Response(
            {
                "tutor": str(tutor.account_id),
                "availability": CalendarAvailabilitySerializer(
                    availability, many=True
                ).data,
                "booked": BookedSessionSerializer(booked_classes, many=True).data,
            }
        )


class TutorClassBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TutorClassBookingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booked_schedule, availability = ScheduleService.create_tutor_booking(
            request.user,
            serializer.validated_data,
        )
        return Response(
            {
                "class": BookedSessionSerializer(booked_schedule.class_id).data,
                "schedule_id": str(booked_schedule.schedule_id),
                "availability_id": str(availability.schedule_id),
            },
            status=201,
        )


class ScheduleView(viewsets.ModelViewSet):
    serializer_class = ScheduleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        "Get shcedules for user"
        return ScheduleService.get_schedules_for_user(self.request.user)

    def perform_create(self, serializer):
        class_data = serializer.validated_data
        schedule = ScheduleService.create_schedule(class_data, self.request.user)
        serializer.instance = schedule

class TutorScheduleView(viewsets.ModelViewSet):
    serializer_class = ScheduleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        "Get shcedules for user"
        return ScheduleService.get_tutor_schedules_for_user(self.request.user)

    def get_serializer_class(self):
        if self.action in {"update", "partial_update"}:
            return TutorScheduleUpdateSerializer
        return self.serializer_class

    def perform_create(self, serializer):
        class_data = serializer.validated_data
        schedule = ScheduleService.create_availability(self.request.user, class_data)
        serializer.instance = schedule

    def perform_update(self, serializer):
        class_data = serializer.validated_data
        schedule = ScheduleService.update_schedule(
            serializer.instance,
            class_data,
            self.request.user,
        )
        serializer.instance = schedule

    def perform_destroy(self, instance):
        if instance.activity_type == "class":
            raise ValidationError(
                "Cancel a booked class by updating its status."
            )
        instance.delete()