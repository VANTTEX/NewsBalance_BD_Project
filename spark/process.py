import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from spark.train_model import main as train_main

if __name__ == '__main__':
    train_main()
