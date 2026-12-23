pipeline {
    agent any

    triggers {
        githubPush()
    }

    options {
        disableConcurrentBuilds()
    }

    environment {
        AWS_DEFAULT_REGION = 'us-east-1'
        ECR_REGISTRY = '689508754593.dkr.ecr.us-east-1.amazonaws.com'
        ECR_REPO = 'flask-student-app'
        EC2_INSTANCE_ID = credentials('ec2-instance-id')
        // MongoDB container used only for tests (same Docker network as Jenkins)
        TEST_MONGO_URI = 'mongodb://flask-mongodb:27017/test_student_db'
        EMAIL_TO = 'anubhavgautam20@gmail.com'
    }

    stages {
        stage('Checkout') {
            steps {
                script {
                    env.FAILED_STAGE = 'Checkout'
                    def scmVars = checkout scm
                    env.COMMIT_SHA = scmVars.GIT_COMMIT
                    env.IMAGE_TAG = scmVars.GIT_COMMIT.take(7)
                    env.IMAGE = "${env.ECR_REGISTRY}/${env.ECR_REPO}:${env.IMAGE_TAG}"
                }
            }
        }

        stage('Install Dependencies') {
            steps {
                script { env.FAILED_STAGE = 'Install Dependencies' }
                sh '''
                    python3 -m venv venv
                    venv/bin/pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                script { env.FAILED_STAGE = 'Test' }
                sh 'MONGO_URI="$TEST_MONGO_URI" venv/bin/python -m pytest test_app.py -v'
            }
        }

        stage('Build Image') {
            steps {
                script { env.FAILED_STAGE = 'Build Image' }
                sh 'docker build -t "$IMAGE" .'
            }
        }

        stage('Push to ECR') {
            steps {
                script { env.FAILED_STAGE = 'Push to ECR' }
                withCredentials([usernamePassword(credentialsId: 'aws-creds',
                        usernameVariable: 'AWS_ACCESS_KEY_ID', passwordVariable: 'AWS_SECRET_ACCESS_KEY')]) {
                    sh '''
                        aws ecr get-login-password | docker login --username AWS --password-stdin "$ECR_REGISTRY"
                        docker push "$IMAGE"
                    '''
                }
            }
        }

        stage('Deploy to EC2') {
            steps {
                script { env.FAILED_STAGE = 'Deploy to EC2' }
                withCredentials([
                        usernamePassword(credentialsId: 'aws-creds',
                            usernameVariable: 'AWS_ACCESS_KEY_ID', passwordVariable: 'AWS_SECRET_ACCESS_KEY'),
                        string(credentialsId: 'app-mongo-uri', variable: 'APP_MONGO_URI'),
                        string(credentialsId: 'app-secret-key', variable: 'APP_SECRET_KEY')]) {
                    sh '''
                        set +x
                        cat > remote.sh <<REMOTE
set -e
aws ecr get-login-password --region $AWS_DEFAULT_REGION | docker login --username AWS --password-stdin $ECR_REGISTRY
docker pull $IMAGE
docker network inspect flask-net >/dev/null 2>&1 || docker network create flask-net
docker start flask-mongodb 2>/dev/null || docker run -d --name flask-mongodb --network flask-net --restart unless-stopped mongo:7
docker rm -f flask-student-app 2>/dev/null || true
docker run -d --name flask-student-app --network flask-net --restart unless-stopped -p 5000:5000 -e MONGO_URI='$APP_MONGO_URI' -e SECRET_KEY='$APP_SECRET_KEY' $IMAGE
REMOTE
                        bash ssm_run.sh remote.sh
                        rm -f remote.sh
                    '''
                }
            }
        }

        stage('Health Check') {
            steps {
                script { env.FAILED_STAGE = 'Health Check' }
                withCredentials([usernamePassword(credentialsId: 'aws-creds',
                        usernameVariable: 'AWS_ACCESS_KEY_ID', passwordVariable: 'AWS_SECRET_ACCESS_KEY')]) {
                    sh '''
                        cat > health.sh <<'REMOTE'
for i in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS http://localhost:5000/health; then exit 0; fi
  sleep 3
done
echo "Health check failed"
docker logs --tail 30 flask-student-app
exit 1
REMOTE
                        bash ssm_run.sh health.sh
                    '''
                }
            }
        }
    }

    post {
        success {
            emailext(
                to: env.EMAIL_TO,
                subject: "✅ SUCCESS: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                body: """Deployment successful.

Branch: main
Git commit: ${env.COMMIT_SHA}
Image tag: ${env.IMAGE_TAG}
ECR image: ${env.IMAGE}
EC2 instance: ${env.EC2_INSTANCE_ID}
Health check: passed
Pipeline run: ${env.BUILD_URL}
"""
            )
        }
        failure {
            emailext(
                to: env.EMAIL_TO,
                subject: "❌ FAILURE: ${env.JOB_NAME} #${env.BUILD_NUMBER} at ${env.FAILED_STAGE}",
                body: """Pipeline failed.

Failed stage: ${env.FAILED_STAGE}
Branch: main
Git commit: ${env.COMMIT_SHA ?: 'not available'}
Logs: ${env.BUILD_URL}console
"""
            )
        }
    }
}
