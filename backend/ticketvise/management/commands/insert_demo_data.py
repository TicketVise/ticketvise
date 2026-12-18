import datetime

from django.core.management import BaseCommand
from django.db import IntegrityError, transaction
from django.utils import timezone
from ticketvise.models.automation import Automation, AutomationCondition
from ticketvise.models.comment import Comment
from ticketvise.models.inbox import Inbox, SchedulingAlgorithm
from ticketvise.models.label import Label
from ticketvise.models.ticket import Ticket, Status
from ticketvise.models.user import User, UserInbox, Role
from ticketvise.models.lti import LTIDomain, LTIClient, LTIDeployment


class Command(BaseCommand):
    """Django command that insert demo data into the database."""

    def handle(self, *args, **options):
        """Handle the command"""
        try:
            self.insert_data()
            print("Successfully populated database with demo data!")
        except IntegrityError as e:
            print("Database seems already populated with demo data, IntegrityError: ", e)

    @transaction.atomic
    def insert_data(self):
        """Insert demo data into the database."""
        # Create users
        User.objects.create(
            username="admin",
            email="info@ticketvise.com",
            first_name="Admin",
            last_name="User",
            avatar_url="https://avatar.iran.liara.run/public/37",
            is_active=True,
            is_staff=True,
            is_superuser=True,
        )
        User.objects.create(
            username="I.Windler",
            email="Isaiah.Windler@nhu.com",
            first_name="Isaiah",
            last_name="Windler",
            avatar_url="https://avatar.iran.liara.run/public/61",
            is_active=True,
        )
        User.objects.create(
            username="C.Johnson",
            email="Cleveland.Johnson@nhu.com",
            first_name="Cleveland",
            last_name="Johnson",
            avatar_url="https://avatar.iran.liara.run/public/97",
            is_active=True,
        )
        User.objects.create(
            username="J.Kassulke",
            email="Jules.Kassulke@nhu.com",
            first_name="Jules",
            last_name="Kassulke",
            avatar_url="https://avatar.iran.liara.run/public/26",
            is_active=True,
        )
        User.objects.create(
            username="D.Halvorson",
            email="Danny.Halvorson@nhu.com",
            first_name="Danny",
            last_name="Halvorson",
            avatar_url="https://avatar.iran.liara.run/public/13",
            is_active=True,
        )
        User.objects.create(
            username="A.Bayer",
            email="Arlene.Bayer@nhu.com",
            first_name="Arlene",
            last_name="Bayer",
            avatar_url="https://avatar.iran.liara.run/public/91",
            is_active=True,
        )
        User.objects.create(
            username="C.Little",
            email="Coleman.Little@nhu.com",
            first_name="Coleman",
            last_name="Little",
            avatar_url="https://avatar.iran.liara.run/public/20",
            is_active=True,
        )
        User.objects.create(
            username="A.Orn",
            email="Alphonso.Orn@nhu.com",
            first_name="Alphonso",
            last_name="Orn",
            avatar_url="https://avatar.iran.liara.run/public/3",
            is_active=True,
        )
        User.objects.create(
            username="L.Torphy",
            email="Laurianne.Torphy@nhu.com",
            first_name="Laurianne",
            last_name="Torphy",
            avatar_url="https://avatar.iran.liara.run/public/56",
            is_active=True,
        )
        User.objects.create(
            username="S.Pfannerstill",
            email="Stacy.Pfannerstill@nhu.com",
            first_name="Stacy",
            last_name="Pfannerstill",
            avatar_url="https://avatar.iran.liara.run/public/47",
            is_active=True,
        )
        
        # Set password for each user
        for user in User.objects.all():
            user.set_password("password")
            user.save()
        
        # Create LTI domains
        LTIDomain.objects.create(domain="canvas.nhu.com")
        
        # Create LTI clients
        LTIClient.objects.create(
            domain_id=LTIDomain.objects.get(domain="canvas.nhu.com"),
            client_id="104982340000019457",
            name="Nova Horizons University",
            auth_login_url="https://canvas.nhu.com/login",
            auth_token_url="https://canvas.nhu.com/token",
            auth_audience="audience",
            key_set_url="https://canvas.nhu.com/keyset",
            key_set="key_set",
            default=True
        )
        
        # Create LTI deployments
        LTIDeployment.objects.create(
            client_id=LTIClient.objects.get(client_id="104982340000019457"),
            deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21",
            name="Faculty of Innovative Systems and Technology",
            description="Specializing in cutting-edge technological advancements, systems design, and digital transformation.",
        )
        LTIDeployment.objects.create(
            client_id=LTIClient.objects.get(client_id="104982340000019457"),
            deployment_id="7f1e:6dac4946c7b5a1f50f00b82344574e4d60cb01",
            name="Faculty of Sustainability and Environmental Science",
            description="Focusing on renewable energy, climate resilience, and sustainable development solutions.",
        )
        LTIDeployment.objects.create(
            client_id=LTIClient.objects.get(client_id="104982340000019457"),
            deployment_id="99c8b:22e0ba4989c3b9a7e89e40d63722324d6c70de43",
            name="Faculty of Human-Centered Design and Humanities",
            description="Combining design thinking, social sciences, and cultural studies to create impactful, user-centered innovations.",
        )
        LTIDeployment.objects.create(
            client_id=LTIClient.objects.get(client_id="104982340000019457"),
            deployment_id="3d45b:ac4957f6b4c0e61e10c73433465d5b90da10",
            name="Faculty of Business and Transformational Leadership",
            description="Emphasizing entrepreneurial strategies, leadership in a digital age, and global business dynamics.",
        )
        LTIDeployment.objects.create(
            client_id=LTIClient.objects.get(client_id="104982340000019457"),
            deployment_id="a912:4bac4959d4c2b8f81d30f74621247c7b80cd32",
            name="Faculty of Data Science and Artificial Intelligence",
            description="Dedicated to AI research, machine learning, big data analytics, and ethical considerations in technology.",
        )

        # Create inboxes
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025132",
            lti_context_id="EN2025132",
            name="Design Thinking and System Innovation",
            scheduling_algorithm=SchedulingAlgorithm.FIXED
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025101",
            lti_context_id="EN2025101",
            name="Introduction to Innovative Systems"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025102",
            lti_context_id="EN2025102",
            name="Systems Thinking for Engineers"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025103",
            lti_context_id="EN2025103",
            name="Digital Systems Architecture"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025104",
            lti_context_id="EN2025104",
            name="Innovative Product Development"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025105",
            lti_context_id="EN2025105",
            name="Prototyping for Innovation"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025106",
            lti_context_id="EN2025106",
            name="Cyber-Physical Systems"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025107",
            lti_context_id="EN2025107",
            name="Human-Centered System Design"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025108",
            lti_context_id="EN2025108",
            name="Systems Integration and Testing"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025109",
            lti_context_id="EN2025109",
            name="Ethics in System Innovation"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025110",
            lti_context_id="EN2025110",
            name="Sustainable Systems Design"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025111",
            lti_context_id="EN2025111",
            name="Advanced Computational Methods"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025112",
            lti_context_id="EN2025112",
            name="Big Data and Systems Analysis"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025113",
            lti_context_id="EN2025113",
            name="AI in Systems Innovation"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025114",
            lti_context_id="EN2025114",
            name="IoT Systems and Applications"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025115",
            lti_context_id="EN2025115",
            name="Innovative Materials and Manufacturing"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025116",
            lti_context_id="EN2025116",
            name="Smart Cities and Systems Innovation"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025117",
            lti_context_id="EN2025117",
            name="Networked Systems and Security"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025118",
            lti_context_id="EN2025118",
            name="Simulation and Modeling for Innovation"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025119",
            lti_context_id="EN2025119",
            name="Collaborative Innovation Systems"
        )
        Inbox.objects.create(
            deployment_id=LTIDeployment.objects.get(deployment_id="210:5e3fab4968e5d3a9e72e20d84512356b6c70ef21"),
            lti_context_label="EN2025120",
            lti_context_id="EN2025120",
            name="Systems Innovation Capstone Project"
        )
        
        # Create labels for the inboxes
        Label.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            name="Lectures"
        )
        Label.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            name="Assignments"
        )
        Label.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            name="Quizzes"
        )
        Label.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            name="Discussions"
        )
        Label.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            name="Feedback"
        )
        Label.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            name="Grades"
        )
        Label.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            name="General"
        )
        
        # Link users to inboxes
        UserInbox.objects.create(
            user=User.objects.get(username="I.Windler"),
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            role=Role.MANAGER
        )
        UserInbox.objects.create(
            user=User.objects.get(username="C.Johnson"),
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            role=Role.AGENT
        )
        UserInbox.objects.create(
            user=User.objects.get(username="J.Kassulke"),
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            role=Role.GUEST
        )
        
        # Create tickets from student in inbox
        ticket = Ticket.objects.create(
            inbox=Inbox.objects.get(lti_context_id="EN2025132"),
            author=User.objects.get(username="J.Kassulke"),
            title="Need help with assignment 1",
            content="I'm having trouble understanding the requirements for assignment 1. Can you help me?",
            status=Status.PENDING,
            date_created=timezone.now() - datetime.timedelta(days=1)
        )
        ticket.labels.add(Label.objects.get(name="Assignments"))
        
        # Create comments for the ticket
        Comment.objects.create(
            ticket=ticket,
            author=User.objects.get(username="C.Johnson"),
            content="Sure, I can help you with that. Let's schedule a meeting to discuss the assignment.",
            is_reply=True
        )
