// CI/CD pipeline for the Notes Board web application (Flask + PostgreSQL)
// Stages: 1 Code Linting -> 2 Code Build -> 3 Containerized Deployment
//         -> 4 Containerized Selenium Testing -> 5 Email Notification (post section)

pipeline {
    agent any

    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    parameters {
        string(name: 'EXPECTED_HEADING', defaultValue: 'Notes Board',
               description: 'Heading the Selenium test expects. Use a wrong value to see a failed run + email.')
    }

    environment {
        APP_IMAGE      = 'notes-app'
        TEST_IMAGE     = 'notes-selenium'
        NETWORK        = 'notes-net'
        DB_CONTAINER   = 'notes_db'
        APP_CONTAINER  = 'notes_app'
        DB_VOLUME      = 'notes_pgdata'
        APP_PORT       = '8000'
        DB_NAME        = 'notesdb'
        DB_USER        = 'notes'
        DB_PASSWORD    = 'notes_pass'
        QA_EMAIL       = 'alipkkp75@gmail.com'
    }

    stages {

        // ------------------------------------------------------------ Stage 1
        stage('Code Linting') {
            steps {
                // fetch the application source code from GitHub
                checkout scm
                sh '''
                    rm -rf reports && mkdir -p reports/lint reports/build reports/selenium
                    docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
                        -v "$PWD":/src -w /src python:3.12-slim sh -c "
                        pip install --user -q flake8 &&
                        python -m flake8 app selenium-tests --count --statistics \
                            --tee --output-file=reports/lint/flake8-report.txt"
                '''
            }
            post {
                always {
                    // linting results are archived (and were printed to the console by --tee)
                    archiveArtifacts artifacts: 'reports/lint/**', allowEmptyArchive: true
                }
            }
        }

        // ------------------------------------------------------------ Stage 2
        stage('Code Build') {
            steps {
                sh '''
                    docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
                        -v "$PWD":/src -w /src python:3.12-slim sh -c "
                        pip install --user -r app/requirements.txt &&
                        python -m compileall -q app &&
                        pip freeze --user > reports/build/dependencies.txt"
                    echo "Resolved dependencies:" && cat reports/build/dependencies.txt
                '''
            }
        }

        // ------------------------------------------------------------ Stage 3
        stage('Containerized Deployment') {
            steps {
                sh '''
                    # one user-defined network so the containers reach each other by name
                    docker network inspect ${NETWORK} >/dev/null 2>&1 || docker network create ${NETWORK}
                    docker rm -f ${APP_CONTAINER} ${DB_CONTAINER} || true
                    docker volume rm ${DB_VOLUME} || true

                    # database server in its own container
                    docker run -d --name ${DB_CONTAINER} --network ${NETWORK} \
                        -e POSTGRES_DB=${DB_NAME} -e POSTGRES_USER=${DB_USER} \
                        -e POSTGRES_PASSWORD=${DB_PASSWORD} \
                        -v ${DB_VOLUME}:/var/lib/postgresql/data postgres:16-alpine
                    for i in $(seq 1 30); do
                        docker exec ${DB_CONTAINER} pg_isready -U ${DB_USER} -d ${DB_NAME} && break
                        sleep 2
                    done

                    # image + container for the web application
                    docker build -t ${APP_IMAGE} app
                    docker run -d --name ${APP_CONTAINER} --network ${NETWORK} \
                        -p ${APP_PORT}:5000 \
                        -e DB_HOST=${DB_CONTAINER} -e DB_NAME=${DB_NAME} \
                        -e DB_USER=${DB_USER} -e DB_PASSWORD=${DB_PASSWORD} ${APP_IMAGE}

                    # verify: application reachable on its port and connected to the database
                    for i in $(seq 1 30); do
                        curl -fsS http://localhost:${APP_PORT}/health && break
                        sleep 2
                    done
                    echo
                    curl -fsS http://localhost:${APP_PORT}/health | grep -q '"database":"connected"'
                    docker ps --filter "name=notes_" --format "table {{.Names}}\\t{{.Image}}\\t{{.Ports}}\\t{{.Status}}"
                    docker exec ${DB_CONTAINER} psql -U ${DB_USER} -d ${DB_NAME} -c '\\dt'
                '''
            }
        }

        // ------------------------------------------------------------ Stage 4
        stage('Containerized Selenium Testing') {
            steps {
                sh '''
                    # separate image containing the Selenium tests and their dependencies
                    docker build -t ${TEST_IMAGE} selenium-tests
                    docker rm -f notes_selenium || true
                    mkdir -p reports/selenium
                    rc=0
                    # tests run on the same network and write the JUnit XML to reports/selenium
                    docker run --name notes_selenium --network ${NETWORK} \
                        -e BASE_URL=http://${APP_CONTAINER}:5000 \
                        -e EXPECTED_HEADING="${EXPECTED_HEADING}" \
                        -v "$PWD/reports/selenium:/tests/reports" ${TEST_IMAGE} || rc=$?
                    docker rm -f notes_selenium || true
                    exit $rc
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/selenium/report.xml'
                    archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
                }
            }
        }
    }

    // ---------------------------------------------------------------- Stage 5
    // Runs for successful AND failed builds, with the JUnit report attached.
    post {
        always {
            emailext(
                to: "${env.QA_EMAIL}",
                subject: "Notes Board CI/CD: ${currentBuild.currentResult} - ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                attachmentsPattern: 'reports/selenium/report.xml',
                body: """Hello,

The Jenkins pipeline has completed.

Build Number : ${env.BUILD_NUMBER}
Status       : ${currentBuild.currentResult}
Build URL    : ${env.BUILD_URL}

The Selenium test report (JUnit XML) is attached as report.xml.

Regards,
Jenkins CI/CD Pipeline
"""
            )
        }
    }
}
