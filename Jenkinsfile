pipeline {
  agent any
  options { timestamps() }
  parameters { string(name: 'CLEANUP_DELAY_MIN', defaultValue: '20', description: 'Minutes to wait before cleanup') }
  environment {
    DOCKER_USER = 'saira129'
    TAG         = "${env.BUILD_NUMBER}"
  }
  stages {

    stage('Code Fetch') {
      steps {
        checkout scm
        sh '''
          echo "Repository : $(git config --get remote.origin.url)"
          echo "Branch     : $(git rev-parse --abbrev-ref HEAD)"
          echo "Commit     : $(git rev-parse --short HEAD)"
          git log -1 --oneline
          echo "Checkout status: OK"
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
      
                      pip install --user --no-cache-dir -r "$s/requirements.txt"
      
                      python -m py_compile "$s/app.py"
                  done
      
                  echo "All services compiled successfully."
              '''
          }
      }


    stage('Unit Tests') {
      agent { docker { image 'python:3.11-slim'; reuseNode true; args '-e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1' } }
      steps {
        sh '''
          pip install --user --no-cache-dir pytest -r product-service/requirements.txt \
              -r order-service/requirements.txt -r frontend/requirements.txt
          for s in frontend product-service order-service; do
            (cd $s && python -m pytest tests -p no:cacheprovider --junitxml=../results-$s.xml)
          done
        '''
      }
      post { always { junit 'results-*.xml' } }
    }

    stage('Docker Build and Push') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'U', passwordVariable: 'P')]) {
          sh '''
            echo "$P" | docker login -u "$U" --password-stdin
            for s in frontend product-service order-service; do
              docker build -t $DOCKER_USER/$s:$TAG -t $DOCKER_USER/$s:latest $s/
              docker push $DOCKER_USER/$s:$TAG
              docker push $DOCKER_USER/$s:latest
            done
          '''
        }
      }
    }

    stage('Functional Tests (Selenium)') {
      steps {
        sh '''
          mkdir -p reports
          docker compose up -d mysql product-service order-service frontend
          docker compose run --rm selenium-tests
        '''
      }
      post {
        always {
          junit allowEmptyResults: true, testResults: 'reports/selenium-results.xml'
          archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
          publishHTML(target: [reportDir: 'reports', reportFiles: 'report.html',
                               reportName: 'Selenium Report', keepAll: true, allowMissing: true, alwaysLinkToLastBuild: true])
          sh 'docker compose down -v || true'
        }
      }
    }

    stage('Deploy to Kubernetes') {
      steps {
        sh '''
          for f in k8s/*.yaml; do
            sed -e "s#__USER__#$DOCKER_USER#g" -e "s#__TAG__#$TAG#g" $f | kubectl apply -f -
          done
          for d in mysql product-service order-service frontend; do
            kubectl rollout status deployment/$d --timeout=300s
          done
          kubectl get pods,svc,hpa,pvc,pv -o wide
          curl -f http://$(minikube ip):30080/
        '''
      }
    }

    stage('Prometheus and Grafana') {
      steps {
        sh '''
          helm repo add prometheus-community https://prometheus-community.github.io/helm-charts || true
          helm repo update
          helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
              -n monitoring --create-namespace -f monitoring/values.yaml --wait --timeout 10m
          kubectl apply -f monitoring/servicemonitor.yaml
          kubectl get pods -n monitoring
        '''
      }
    }

    stage('Cleanup') {
      steps {
        echo "Waiting ${params.CLEANUP_DELAY_MIN} minutes so you can verify the app and run load tests..."
        sleep(time: params.CLEANUP_DELAY_MIN.toInteger(), unit: 'MINUTES')
        sh '''
          docker compose down -v --rmi local --remove-orphans || true
          docker container prune -f || true
          docker images "$DOCKER_USER/*" -q | sort -u | xargs -r docker rmi -f || true
          kubectl delete -f monitoring/servicemonitor.yaml --ignore-not-found || true
          kubectl delete -f k8s/ --ignore-not-found || true
          helm uninstall monitoring -n monitoring || true
          kubectl delete ns monitoring --ignore-not-found || true
        '''
      }
    }
  }
  post { failure { echo 'Pipeline failed: later stages were skipped automatically.' } }
}
