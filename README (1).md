# Flask Student Registration System

A Flask app with MongoDB to add, view, update and delete students. A Jenkins pipeline tests it,
builds a Docker image, pushes it to Amazon ECR, deploys it on EC2 and sends an email with the result.

## Pipeline stages

Checkout -> Install Dependencies -> Test -> Build Image -> Push to ECR -> Deploy to EC2 -> Health Check -> Email

If any stage fails, the later stages do not run and a failure email names the failed stage.
The image is tagged with the short Git commit SHA.

## Prerequisites

- ECR repository `flask-student-app` in `us-east-1`
- EC2 instance (Amazon Linux 2023) with Docker and AWS CLI, and the SSM agent running
- IAM role on EC2: `AmazonEC2ContainerRegistryReadOnly` and `AmazonSSMManagedInstanceCore`
- Security group: inbound TCP 5000. Port 22 is not needed.
- IAM user for Jenkins with permission to push to ECR and to use `ssm:SendCommand` and `ssm:GetCommandInvocation`
- Jenkins with Docker CLI, AWS CLI, Python 3, and the Git, GitHub, Pipeline and Email Extension plugins
- A MongoDB container named `flask-mongodb` on the same Docker network as Jenkins (for tests)

## Jenkins credentials

Add these in Manage Jenkins -> Credentials. No secret is stored in this repository.

| ID | Type | Value |
|---|---|---|
| `aws-creds` | Username with password | AWS access key ID and secret access key |
| `ec2-instance-id` | Secret text | EC2 instance ID |
| `app-mongo-uri` | Secret text | `mongodb://flask-mongodb:27017/student_db` |
| `app-secret-key` | Secret text | Any long random text |

SMTP settings (smtp.gmail.com, port 465, app password) are configured in Manage Jenkins -> System.

## Trigger

A GitHub webhook sends every push to `<jenkins-url>/github-webhook/`. The job uses
"GitHub hook trigger for GITScm polling" and builds the `main` branch.

## Why SSM is used to reach EC2

No SSH key has to be stored and port 22 stays closed. Access is controlled through IAM.
The app settings are sent to the instance as part of the SSM command, so access to SSM
command history should be limited.

## Run locally

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

`GET /health` returns 200 when MongoDB is reachable and 503 when it is not.

## Run tests

A MongoDB server must be running.

```bash
python -m pytest test_app.py -v
```

## Manual deployment (if Jenkins is not available)

On your machine, replace `TAG` with the short commit SHA:

```bash
REGISTRY=689508754593.dkr.ecr.us-east-1.amazonaws.com
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $REGISTRY
docker build -t $REGISTRY/flask-student-app:TAG .
docker push $REGISTRY/flask-student-app:TAG
```

On the EC2 instance (Session Manager):

```bash
REGISTRY=689508754593.dkr.ecr.us-east-1.amazonaws.com
aws ecr get-login-password --region us-east-1 | sudo docker login --username AWS --password-stdin $REGISTRY
sudo docker pull $REGISTRY/flask-student-app:TAG
sudo docker network inspect flask-net >/dev/null 2>&1 || sudo docker network create flask-net
sudo docker start flask-mongodb || sudo docker run -d --name flask-mongodb --network flask-net --restart unless-stopped mongo:7
sudo docker rm -f flask-student-app
sudo docker run -d --name flask-student-app --network flask-net --restart unless-stopped -p 5000:5000 \
  -e MONGO_URI=mongodb://flask-mongodb:27017/student_db -e SECRET_KEY=your-secret \
  $REGISTRY/flask-student-app:TAG
curl http://localhost:5000/health
```
