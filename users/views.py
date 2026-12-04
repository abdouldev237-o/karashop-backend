from django.db import transaction

from rest_framework import generics, status

from rest_framework.views import APIView

from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
)

from rest_framework.response import Response

from rest_framework_simplejwt.tokens import RefreshToken

from .models import Profile

from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
    ProfileSerializer,
)


# ==========================================================
# REGISTER VIEW
# POST /api/auth/register/
# ==========================================================

class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer

    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(

            data=request.data

        )

        serializer.is_valid(raise_exception=True)

        # Create user and automatic profile
        user = serializer.save()

        # Return user information without passwords
        return Response(

            UserSerializer(

                user,

                context={"request": request},

            ).data,

            status=status.HTTP_201_CREATED,

        )


# ==========================================================
# LOGIN VIEW
# POST /api/auth/login/
# ==========================================================

class LoginView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = LoginSerializer(

            data=request.data,

            context={"request": request},

        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        # Generate JWT refresh token
        refresh = RefreshToken.for_user(user)

        # Generate access token from refresh token
        access = refresh.access_token

        # Return tokens and user information
        return Response(

            {

                "message": "Login successful.",

                "refresh": str(refresh),

                "access": str(access),

                "user": UserSerializer(

                    user,

                    context={"request": request},

                ).data,

            },

            status=status.HTTP_200_OK,

        )


# ==========================================================
# CURRENT USER VIEW
# GET /api/auth/me/
# ==========================================================

class MeView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        serializer = UserSerializer(

            request.user,

            context={"request": request},

        )

        return Response(

            serializer.data,

            status=status.HTTP_200_OK,

        )


# ==========================================================
# CURRENT PROFILE VIEW
# GET /api/profile/me/
# PATCH /api/profile/me/
# ==========================================================

class ProfileMeView(APIView):

    permission_classes = [IsAuthenticated]

    # ------------------------------------------------------
    # GET PROFILE
    # ------------------------------------------------------

    def get(self, request):

        profile = request.user.profile

        serializer = ProfileSerializer(

            profile,

            context={"request": request},

        )

        return Response(

            serializer.data,

            status=status.HTTP_200_OK,

        )

    # ------------------------------------------------------
    # PATCH PROFILE
    # ------------------------------------------------------

    @transaction.atomic

    def patch(self, request):

        profile = request.user.profile

        serializer = ProfileSerializer(

            profile,

            data=request.data,

            partial=True,

            context={"request": request},

        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(

            serializer.data,

            status=status.HTTP_200_OK,

        )