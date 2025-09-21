#!/bin/bash
# run_tests.sh - Скрипт для запуска различных типов тестов

set -e  # Exit on error

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}     DICOM Medical Service - Test Runner${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}\n"

# Функция для вывода заголовков
print_header() {
    echo -e "\n${YELLOW}▶ $1${NC}"
    echo "─────────────────────────────────────────"
}

# Проверка наличия виртуального окружения
if [ ! -d "venv" ]; then
    echo -e "${RED}Error: Virtual environment not found!${NC}"
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    pip install -r test_requirements.txt
else
    source venv/bin/activate
fi

# Обработка аргументов
TEST_TYPE=${1:-all}
VERBOSE=${2:-normal}

case $TEST_TYPE in
    "unit")
        print_header "Running Unit Tests"
        pytest tests/ -m unit -v
        ;;
    
    "integration")
        print_header "Running Integration Tests"
        pytest tests/ -m integration -v
        ;;
    
    "api")
        print_header "Running API Tests"
        pytest tests/test_api.py -v
        ;;
    
    "security")
        print_header "Running Security Tests"
        pytest tests/ -m security -v
        
        print_header "Running Bandit Security Scan"
        bandit -r app/ -f json -o security_report.json || true
        
        print_header "Checking Dependencies for Vulnerabilities"
        safety check --json || true
        ;;
    
    "performance")
        print_header "Running Performance Tests"
        pytest tests/ -m performance -v --timeout=300
        ;;
    
    "coverage")
        print_header "Running Tests with Coverage"
        pytest tests/ --cov=app --cov-report=html --cov-report=term-missing
        echo -e "${GREEN}Coverage report generated in htmlcov/index.html${NC}"
        ;;
    
    "parallel")
        print_header "Running Tests in Parallel"
        pytest tests/ -n auto -v
        ;;
    
    "quick")
        print_header "Running Quick Tests (excluding slow)"
        pytest tests/ -m "not slow" -v
        ;;
    
    "failed")
        print_header "Re-running Failed Tests"
        pytest tests/ --lf -v
        ;;
    
    "debug")
        print_header "Running Tests in Debug Mode"
        pytest tests/ -vvv --tb=long --pdb-trace
        ;;
    
    "docker")
        print_header "Running Tests in Docker"
        docker-compose -f docker-compose.test.yml up --build --abort-on-container-exit
        docker-compose -f docker-compose.test.yml down -v
        ;;
    
    "ci")
        print_header "Running CI Pipeline Tests"
        # Линтинг
        echo "Running linting..."
        flake8 app/ --max-line-length=100 --exclude=__pycache__
        black --check app/
        isort --check-only app/
        
        # Type checking
        echo "Running type checking..."
        mypy app/ --ignore-missing-imports
        
        # Tests with coverage
        echo "Running tests with coverage..."
        pytest tests/ --cov=app --cov-report=xml --cov-report=term-missing
        
        # Security scan
        echo "Running security scan..."
        bandit -r app/ -f json -o security_report.json
        safety check --json
        ;;
    
    "all")
        print_header "Running All Tests"
        
        # Линтинг
        echo -e "\n${YELLOW}▶ Code Quality Checks${NC}"
        flake8 app/ --max-line-length=100 --exclude=__pycache__ || true
        
        # Все тесты
        echo -e "\n${YELLOW}▶ Running Test Suite${NC}"
        pytest tests/ -v --cov=app --cov-report=html --cov-report=term
        
        # Security
        echo -e "\n${YELLOW}▶ Security Scan${NC}"
        bandit -r app/ || true
        ;;
    
    "clean")
        print_header "Cleaning Test Artifacts"
        rm -rf .pytest_cache
        rm -rf htmlcov
        rm -rf .coverage
        rm -f security_report.json
        rm -f test.db
        rm -rf __pycache__
        find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
        find . -type f -name "*.pyc" -delete
        echo -e "${GREEN}Test artifacts cleaned${NC}"
        ;;
    
    "help"|*)
        echo "Usage: $0 [TEST_TYPE] [VERBOSE]"
        echo ""
        echo "TEST_TYPE options:"
        echo "  all         - Run all tests (default)"
        echo "  unit        - Run unit tests only"
        echo "  integration - Run integration tests only"
        echo "  api         - Run API tests only"
        echo "  security    - Run security tests and scans"
        echo "  performance - Run performance tests"
        echo "  coverage    - Run tests with coverage report"
        echo "  parallel    - Run tests in parallel"
        echo "  quick       - Run quick tests (exclude slow)"
        echo "  failed      - Re-run only failed tests"
        echo "  debug       - Run tests in debug mode"
        echo "  docker      - Run tests in Docker container"
        echo "  ci          - Run full CI pipeline"
        echo "  clean       - Clean test artifacts"
        echo "  help        - Show this help message"
        echo ""
        echo "Examples:"
        echo "  $0 api        # Run API tests"
        echo "  $0 coverage   # Run tests with coverage"
        echo "  $0 quick      # Run quick tests"
        ;;
esac

echo -e "\n${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}     Test run completed!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"