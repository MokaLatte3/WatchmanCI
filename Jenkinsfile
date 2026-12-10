pipeline {
    agent any

    stages {
        stage('Setup') {
            steps {
                bat 'python -m venv .venv'
                bat '.venv\\Scripts\\python -m pip install -r requirements.txt'
            }
        }
        stage('Test') {
            steps {
                bat '.venv\\Scripts\\python -m unittest discover -v'
            }
        }
    }

    post {
        success {
            script { notifyWebex('SUCCESS') }
        }
        failure {
            script { notifyWebex('FAILURE') }
        }
    }
}

// Runs notify.py. "|| exit /b 0" so a Webex problem never fails the build.
def notifyWebex(String status) {
    withCredentials([
        string(credentialsId: 'webex-token', variable: 'WEBEX_TOKEN'),
        string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
    ]) {
        withEnv(['GITHUB_REPO=MokaLatte3/WatchmanCI']) {
            bat ".venv\\Scripts\\python notify.py --status ${status} --job \"${env.JOB_NAME}\" --build ${env.BUILD_NUMBER} --branch \"${env.GIT_BRANCH}\" --sha ${env.GIT_COMMIT} --duration-ms ${currentBuild.duration} --url \"${env.BUILD_URL}\" || exit /b 0"
        }
    }
}