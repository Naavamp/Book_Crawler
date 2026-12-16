import time

from crawler import crawl
from general_database import GeneralDB
from results import check, load_totals, save_totals
from settings import CrawlSettings

begin = time.perf_counter()
db = GeneralDB(CrawlSettings().db_file)
counts = crawl(db, {"pages": 0, "external": 0, "broken": 0})
print(counts)
print(f"time: {time.perf_counter() - begin:.1f} s")
save_totals(db, counts)
check(load_totals())