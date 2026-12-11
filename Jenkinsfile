pipeline {
    agent any

    stages {
        stage('Setup') {
            steps {
                bat '"C:\\Users\\USER\\AppData\\Local\\Programs\\Python\\Python312\\python.exe" -m venv .venv'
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

// Runs notify.py after the tests. A notify problem must never fail the build.
def notifyWebex(String status) {
    try {
        withCredentials([
            string(credentialsId: 'webex-token', variable: 'WEBEX_TOKEN'),
            string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID'),
            string(credentialsId: 'github-token', variable: 'GITHUB_TOKEN')
        ]) {
            withEnv(['GITHUB_REPO=MokaLatte3/WatchmanCI']) {
                bat ".venv\\Scripts\\python notify.py --status ${status} --job \"${env.JOB_NAME}\" --build ${env.BUILD_NUMBER} --branch \"${env.GIT_BRANCH}\" --sha ${env.GIT_COMMIT} --duration-ms ${currentBuild.duration} --url \"${env.BUILD_URL}\" || exit /b 0"
            }
        }
    } catch (Exception e) {
        echo "Webex notify skipped: ${e.message}"
    }
}