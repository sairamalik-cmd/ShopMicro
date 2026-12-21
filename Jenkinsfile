
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    parameters {
        string(
            name: 'CLEANUP_DELAY_MIN',
            defaultValue: '120',
            description: 'Minutes to wait before cleanup'
        )

        booleanParam(
            name: 'RUN_CLEANUP',
            defaultValue: false,
            description: 'Delete deployment after verification'
        )
    }

    environment {
        DOCKER_USER = 'saira129'
        TAG = "${BUILD_NUMBER}"
    }

    stages {

        stage('Code Fetch') {
            steps {
                checkout scm

                sh '''
                    echo "Repository: $(git config --get remote.origin.url)"
                    echo "Commit: $(git rev-parse --short HEAD)"
                    echo "Code checkout successful"
                '''
            }
        }

        stage('Validate Source') {
            steps {
                sh '''
                    set -e

                    echo "Checking service source files..."

                    for s in frontend product-service order-service; do
                        if [ ! -f "$s/app.py" ]; then
                            echo "ERROR: Missing $s/app.py"
                            exit 1
                        fi

                        if [ ! -f "$s/requirements.txt" ]; then
                            echo "ERROR: Missing $s/requirements.txt"
                            exit 1
                        fi

                        echo "$s source files found"
                    done

                    echo "Source validation successful"
                '''
            }
        }

        stage('Build') {
            agent {
                docker {
                    image 'python:3.11-slim'
                    reuseNode true
                    args '-e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1'
                }
            }

            steps {
                sh '''
                    set -e

                    for s in frontend product-service order-service; do
                        echo "Building $s"

                        pip install --user --no-cache-dir \
                            -r "$s/requirements.txt"

                        python -m py_compile "$s/app.py"
                    done

                    echo "All services compiled successfully"
                '''
            }
        }

        stage('Unit Tests') {
            agent {
                docker {
                    image 'python:3.11-slim'
                    reuseNode true
                    args '-e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1'
                }
            }

            steps {
                sh '''
                    set -e

                    mkdir -p reports

                    pip install --user --no-cache-dir pytest

                    for s in frontend product-service order-service; do
                        echo "Testing $s"

                        pip install --user --no-cache-dir \
                            -r "$s/requirements.txt"

                        if [ -d "$s/tests" ]; then
                            (
                                cd "$s"
                                python -m pytest tests \
                                    -p no:cacheprovider \
                                    --junitxml="../reports/results-$s.xml"
                            )
                        else
                            echo "No unit tests found for $s. Skipping."
                        fi
                    done
                '''
            }

            post {
                always {
                    junit(
                        allowEmptyResults: true,
                        testResults: 'reports/results-*.xml'
                    )
                }
            }
        }

        stage('Docker Build and Push') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'U',
                        passwordVariable: 'P'
                    )
                ]) {
                    sh '''
                        set -e

                        echo "$P" | docker login \
                            -u "$U" --password-stdin

                        for s in frontend product-service order-service; do
                            echo "Building Docker image: $s"

                            docker build \
                                -t "$DOCKER_USER/$s:$TAG" \
                                -t "$DOCKER_USER/$s:latest" \
                                "$s/"

                            docker push "$DOCKER_USER/$s:$TAG"
                            docker push "$DOCKER_USER/$s:latest"
                        done

                        docker logout
                    '''
                }
            }
        }

        stage('Functional Tests (Selenium)') {
            steps {
                sh '''
                    set -e

                    mkdir -p reports

                    echo "Starting application containers..."

                    docker compose up -d \
                        mysql product-service order-service frontend

                    echo "Building and running Selenium tests..."

                    docker compose run --build --rm selenium-tests
                '''
            }

            post {
                always {
                    junit(
                        allowEmptyResults: true,
                        testResults: 'reports/selenium-results.xml'
                    )

                    archiveArtifacts(
                        artifacts: 'reports/**',
                        allowEmptyArchive: true
                    )

                    publishHTML(target: [
                        reportDir: 'reports',
                        reportFiles: 'report.html',
                        reportName: 'Selenium Report',
                        keepAll: true,
                        allowMissing: true,
                        alwaysLinkToLastBuild: true
                    ])

                    sh 'docker compose down -v || true'
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                sh '''
                    set -e

                    echo "Deploying Kubernetes resources..."

                    for f in k8s/*.yaml; do
                        sed \
                            -e "s#__USER__#$DOCKER_USER#g" \
                            -e "s#__TAG__#$TAG#g" "$f" \
                            | kubectl apply -f -
                    done

                    for d in mysql product-service order-service frontend; do
                        kubectl rollout status deployment/$d \
                            --timeout=300s
                    done

                    echo "Kubernetes resources:"
                    kubectl get pods,svc,hpa,pvc,pv -o wide

                    echo "Checking application..."
                    curl -f "http://$(minikube ip):30080/"
                '''
            }
        }

        stage('Prometheus and Grafana') {
            steps {
                sh '''
                    set -e

                    helm repo add prometheus-community \
                        https://prometheus-community.github.io/helm-charts || true

                    helm repo update

                    helm upgrade --install monitoring \
                        prometheus-community/kube-prometheus-stack \
                        -n monitoring \
                        --create-namespace \
                        -f monitoring/values.yaml \
                        --wait \
                        --timeout 10m

                    kubectl apply -f monitoring/servicemonitor.yaml

                    kubectl get pods -n monitoring
                '''
            }
        }

        stage('Cleanup') {
            when {
                expression {
                    return params.RUN_CLEANUP
                }
            }

            steps {
                echo "Waiting ${params.CLEANUP_DELAY_MIN} minutes before cleanup"

                sleep(
                    time: params.CLEANUP_DELAY_MIN.toInteger(),
                    unit: 'MINUTES'
                )

                sh '''
                    docker compose down -v --remove-orphans || true

                    kubectl delete -f monitoring/servicemonitor.yaml \
                        --ignore-not-found || true

                    kubectl delete -f k8s/ \
                        --ignore-not-found || true

                    helm uninstall monitoring -n monitoring || true

                    kubectl delete ns monitoring \
                        --ignore-not-found || true
                '''
            }
        }
    }

    post {
        success {
            echo 'ShopMicro pipeline completed successfully.'
        }

        failure {
            echo 'ShopMicro pipeline failed. Check the stage logs.'
        }

        always {
            echo 'Pipeline execution finished.'
        }
    }
}
