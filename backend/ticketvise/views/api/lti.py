from django.db.models import Count, F, Q
from django.db.models.functions import ExtractYear
from rest_framework.serializers import ModelSerializer, SerializerMethodField
from rest_framework.generics import ListAPIView, RetrieveAPIView
from ticketvise.models.user import Role, UserInbox
from ticketvise.models.ticket import Ticket
from ticketvise.models.inbox import Inbox
from ticketvise.models.lti import LTIDomain, LTIClient, LTIDeployment
from ticketvise.views.api import UserSerializer
from ticketvise.views.api.security import UserIsSuperUserPermission


class LTIDeploymentSerializer(ModelSerializer):
    class Meta:
        model = LTIDeployment
        fields = '__all__'
        
        
COORDINATOR_FIELDS = ["id", "first_name", "last_name", "username", "avatar_url"]


class DeploymentInboxSerializer(ModelSerializer):
    """
    Lightweight inbox representation for the admin deployment overview. The coordinator of every inbox is looked up
    in bulk by :class:`LTIDeploymentWithInboxesSerializer` and passed via the ``coordinators`` context, so serializing
    an inbox does not query the database.
    """
    coordinator = SerializerMethodField()

    def get_coordinator(self, obj):
        # Like InboxSerializer, an inbox without coordinator gets an object with empty fields instead of null.
        return UserSerializer(self.context['coordinators'].get(obj.id), fields=COORDINATOR_FIELDS).data

    class Meta:
        model = Inbox
        fields = ["id", "name", "color", "image", "scheduling_algorithm", "lti_context_label", "is_active",
                  "date_created", "coordinator"]


class LTIDeploymentWithInboxesSerializer(ModelSerializer):
    inboxes = SerializerMethodField()
    statistics = SerializerMethodField()

    def get_inboxes(self, obj):
        inboxes = list(Inbox.objects.filter(deployment_id=obj.id).order_by('-date_created'))
        context = {**self.context, 'coordinators': self.get_coordinators(obj, inboxes)}
        return DeploymentInboxSerializer(inboxes, many=True, context=context).data

    @staticmethod
    def get_coordinators(obj, inboxes):
        """
        Same rules as :meth:`Inbox.get_coordinator`, but for all inboxes of the deployment in a single query: the
        visible coordinator if one is set (and still a member), otherwise the manager that joined TicketVise first.
        """
        relationships = UserInbox.objects.filter(inbox__deployment_id=obj.id) \
            .filter(Q(role=Role.MANAGER) | Q(user_id=F('inbox__visible_coordinator_id'))) \
            .select_related('user').order_by('user__date_created', 'user_id')

        visible = {inbox.id: inbox.visible_coordinator_id for inbox in inboxes}
        coordinators = {}
        for relationship in relationships:
            inbox_id = relationship.inbox_id
            if visible[inbox_id]:
                if relationship.user_id == visible[inbox_id]:
                    coordinators[inbox_id] = relationship.user
            elif relationship.role == Role.MANAGER:
                coordinators.setdefault(inbox_id, relationship.user)

        return coordinators

    def get_statistics(self, obj):
        user_inboxes = UserInbox.objects.filter(inbox__deployment_id=obj.id)
        users_per_year = user_inboxes.annotate(year=ExtractYear('date_created')) \
            .values('year').annotate(count=Count('id')).order_by('year')

        return {
            'tickets': Ticket.objects.filter(inbox__deployment_id=obj.id).count(),
            'users': user_inboxes.values('user_id').distinct().count(),
            'usersPerYear': {
                'labels': [row['year'] for row in users_per_year],
                'data': [row['count'] for row in users_per_year],
            },
        }

    class Meta:
        model = LTIDeployment
        fields = ['id', 'client_id', 'deployment_id', 'name', 'description', 'inboxes', 'statistics']


class LTIClientSerializer(ModelSerializer):
    deployments = SerializerMethodField()
    deployment_ids = SerializerMethodField()

    def get_deployments(self, obj):
        return LTIDeploymentSerializer(LTIDeployment.objects.filter(client_id=obj.id), many=True).data
    
    def get_deployment_ids(self, obj):
        return [deployment['deployment_id'] for deployment in self.get_deployments(obj)]

    class Meta:
        model = LTIClient
        fields = ['client_id', 'name', 'auth_login_url', 'auth_token_url', 'auth_audience', 'key_set_url', 'key_set', 'default', 'deployments', 'deployment_ids']


class LTIDomainSerializer(ModelSerializer):
    clients = SerializerMethodField()

    def get_clients(self, obj):
        return LTIClientSerializer(LTIClient.objects.filter(domain_id=obj.id), many=True).data

    class Meta:
        model = LTIDomain
        fields = ['domain', 'clients']


class LTIApiView(ListAPIView):
    permission_classes = [UserIsSuperUserPermission]
    queryset = LTIDomain.objects.all()
    serializer_class = LTIDomainSerializer

    def get_queryset(self):
        return LTIDomain.objects.all()


class LTIDeploymentApiView(RetrieveAPIView):
    permission_classes = [UserIsSuperUserPermission]
    serializer_class = LTIDeploymentWithInboxesSerializer
    queryset = LTIDeployment.objects.all()
