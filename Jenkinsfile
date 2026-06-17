pipeline {
    agent {
        kubernetes {
            yaml '''
                apiVersion: v1
                kind: Pod
                spec:
                  containers:
                  - name: python
                    image: python:3.12-slim
                    command: [cat]
                    tty: true
                  - name: docker
                    image: docker:24-dind
                    securityContext:
                      privileged: true
                  - name: terraform
                    image: hashicorp/terraform:1.7
                    command: [cat]
                    tty: true
            '''
        }
    }

    environment {
        ACR_NAME        = credentials('acr-login-server')
        ANTHROPIC_KEY   = credentials('anthropic-api-key')
        IMAGE_NAME      = "${ACR_NAME}/devops-ai-copilot"
        IMAGE_TAG       = "${GIT_COMMIT[0..7]}"
        TF_VAR_anthropic_api_key = "${ANTHROPIC_KEY}"
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '20'))
        timeout(time: 30, unit: 'MINUTES')
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.GIT_SHORT = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = env.GIT_SHORT
                }
            }
        }

        stage('Lint & Test') {
            steps {
                container('python') {
                    sh '''
                        pip install --quiet -r requirements.txt
                        pip install --quiet ruff pytest
                        ruff check src/ copilot.py
                        pytest tests/ -v --tb=short || true
                    '''
                }
            }
        }

        stage('Build Image') {
            steps {
                container('docker') {
                    sh """
                        docker build -t ${IMAGE_NAME}:${IMAGE_TAG} .
                        docker tag ${IMAGE_NAME}:${IMAGE_TAG} ${IMAGE_NAME}:latest
                    """
                }
            }
        }

        stage('Push to ACR') {
            when { branch 'main' }
            steps {
                container('docker') {
                    withCredentials([usernamePassword(credentialsId: 'acr-credentials',
                                                      usernameVariable: 'ACR_USER',
                                                      passwordVariable: 'ACR_PASS')]) {
                        sh """
                            docker login ${ACR_NAME} -u ${ACR_USER} -p ${ACR_PASS}
                            docker push ${IMAGE_NAME}:${IMAGE_TAG}
                            docker push ${IMAGE_NAME}:latest
                        """
                    }
                }
            }
        }

        stage('Terraform Plan') {
            when { branch 'main' }
            steps {
                container('terraform') {
                    dir('terraform') {
                        withCredentials([azureServicePrincipal('azure-sp')]) {
                            sh '''
                                export ARM_CLIENT_ID=$AZURE_CLIENT_ID
                                export ARM_CLIENT_SECRET=$AZURE_CLIENT_SECRET
                                export ARM_TENANT_ID=$AZURE_TENANT_ID
                                export ARM_SUBSCRIPTION_ID=$AZURE_SUBSCRIPTION_ID
                                terraform init -input=false
                                terraform validate
                                terraform plan -input=false -out=tfplan
                            '''
                        }
                    }
                }
            }
        }

        stage('Deploy to AKS') {
            when { branch 'main' }
            steps {
                container('terraform') {
                    dir('terraform') {
                        withCredentials([azureServicePrincipal('azure-sp')]) {
                            sh '''
                                export ARM_CLIENT_ID=$AZURE_CLIENT_ID
                                export ARM_CLIENT_SECRET=$AZURE_CLIENT_SECRET
                                export ARM_TENANT_ID=$AZURE_TENANT_ID
                                export ARM_SUBSCRIPTION_ID=$AZURE_SUBSCRIPTION_ID
                                terraform apply -input=false -auto-approve tfplan
                            '''
                        }
                    }
                }
                container('docker') {
                    sh """
                        az aks get-credentials --resource-group copilot-production-rg --name copilot-production-aks --overwrite-existing
                        kubectl set image deployment/devops-ai-copilot copilot=${IMAGE_NAME}:${IMAGE_TAG} -n monitoring
                        kubectl rollout status deployment/devops-ai-copilot -n monitoring --timeout=5m
                    """
                }
            }
        }
    }

    post {
        failure {
            echo "Pipeline failed on branch ${GIT_BRANCH} at commit ${IMAGE_TAG}"
        }
        success {
            echo "Successfully deployed ${IMAGE_NAME}:${IMAGE_TAG}"
        }
    }
}
