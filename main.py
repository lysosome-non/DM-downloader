"""增强版网络内容爬取工具 - 主入口"""
import asyncio
import argparse
import sys
from pathlib import Path
from typing import List, Optional

from core.crawler import NovelCrawler
from utils.config import load_config, Config
from utils.validators import URLValidator
from utils.file_utils import FileUtils
from progress.display import ProgressDisplay


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description="增强版网络内容爬取工具 - 支持多网站、多任务并行下载",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 爬取单个网站
  python main.py --url "https://czbooks.net/n/cp19dpn"
  
  # 爬取多个网站
  python main.py --urls "https://czbooks.net/n/cp19dpn" "https://m.wfxs.tw/xs-1476978/"
  
  # 使用配置文件
  python main.py --config config.yaml --url "..."
  
  # 指定输出目录
  python main.py --url "..." --output "D:/Downloads/Novels"
  
  # 显示详细进度
  python main.py --url "..." --verbose
        """
    )
    
    # URL参数
    url_group = parser.add_mutually_exclusive_group(required=True)
    url_group.add_argument(
        '--url',
        type=str,
        help='单个小说页面URL'
    )
    url_group.add_argument(
        '--urls',
        nargs='+',
        help='多个小说页面URL'
    )
    url_group.add_argument(
        '--url-file',
        type=str,
        help='包含URL列表的文件路径'
    )
    
    # 配置参数
    parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='配置文件路径 (默认: config.yaml)'
    )
    
    # 输出参数
    parser.add_argument(
        '--output',
        type=str,
        help='输出目录路径'
    )
    
    # 爬取参数
    parser.add_argument(
        '--max-concurrent',
        type=int,
        help='最大并发网站数'
    )
    
    parser.add_argument(
        '--delay',
        type=float,
        help='章节间延迟（秒）'
    )
    
    # 其他选项
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='显示详细输出'
    )
    
    parser.add_argument(
        '--no-merge',
        action='store_true',
        help='不合并章节为单个文件'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )
    
    return parser


def load_urls(args) -> List[str]:
    """加载URL列表
    
    Args:
        args: 命令行参数
        
    Returns:
        URL列表
    """
    urls = []
    
    if args.url:
        urls = [args.url]
    elif args.urls:
        urls = args.urls
    elif args.url_file:
        # 从文件加载URL
        try:
            with open(args.url_file, 'r', encoding='utf-8') as f:
                urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        except Exception as e:
            print(f"错误: 无法读取URL文件: {e}")
            sys.exit(1)
    
    # 验证URL
    valid_urls = []
    for url in urls:
        url = URLValidator.normalize_url(url)
        if URLValidator.is_valid_url(url):
            if URLValidator.is_supported(url):
                valid_urls.append(url)
            else:
                print(f"警告: 不支持的URL，已跳过: {url}")
        else:
            print(f"警告: 无效的URL，已跳过: {url}")
    
    return valid_urls


def update_config_from_args(config: Config, args) -> Config:
    """根据命令行参数更新配置
    
    Args:
        config: 配置对象
        args: 命令行参数
        
    Returns:
        更新后的配置对象
    """
    if args.output:
        config.output.base_dir = args.output
    
    if args.max_concurrent:
        config.crawler.max_concurrent_sites = args.max_concurrent
    
    if args.delay:
        config.rate_limit.delay_between_chapters = args.delay
    
    if args.no_merge:
        config.output.merge_chapters = False
    
    return config


async def main():
    """主函数"""
    # 解析命令行参数
    parser = create_parser()
    args = parser.parse_args()
    
    # 打印欢迎信息
    console = ProgressDisplay().console
    console.print("[bold cyan]" + "=" * 60)
    console.print("[bold cyan]  增强版网络内容爬取工具 v1.0.0")
    console.print("[bold cyan]" + "=" * 60)
    console.print()
    
    # 加载配置
    try:
        config = load_config(args.config)
        console.print(f"[green]✓[/green] 已加载配置: {args.config}")
    except Exception as e:
        console.print(f"[yellow]⚠[/yellow] 使用默认配置 ({e})")
        config = Config()
    
    # 根据命令行参数更新配置
    config = update_config_from_args(config, args)
    
    # 加载URL列表
    urls = load_urls(args)
    
    if not urls:
        console.print("[bold red]错误: 没有有效的URL需要处理[/bold red]")
        sys.exit(1)
    
    console.print(f"[green]✓[/green] 已加载 {len(urls)} 个URL")
    
    # 显示配置信息
    console.print()
    console.print("[bold]配置信息:[/bold]")
    console.print(f"  输出目录: {config.get_output_dir()}")
    console.print(f"  最大并发: {config.crawler.max_concurrent_sites}")
    console.print(f"  章节延迟: {config.rate_limit.delay_between_chapters}秒")
    console.print(f"  合并章节: {'是' if config.output.merge_chapters else '否'}")
    console.print()
    
    # 创建爬虫并执行
    async with NovelCrawler(config) as crawler:
        try:
            if len(urls) == 1:
                # 单本下载
                book = await crawler.crawl_book(urls[0])
                if book:
                    console.print()
                    console.print(f"[bold green]下载成功![/bold green]")
                    console.print(f"  书名: {book.title}")
                    console.print(f"  作者: {book.author}")
                    console.print(f"  章节: {book.chapter_count}")
                else:
                    console.print("[bold red]下载失败[/bold red]")
            else:
                # 多本并行下载
                books = await crawler.crawl_multiple(urls)
                
                console.print()
                console.print("[bold]下载完成统计:[/bold]")
                console.print(f"  成功: {len(books)}/{len(urls)}")
                
                for book in books:
                    console.print(f"    ✓ {book.title}")
        
        except KeyboardInterrupt:
            console.print()
            console.print("[yellow]用户中断下载[/yellow]")
        
        except Exception as e:
            console.print()
            console.print(f"[bold red]错误: {e}[/bold red]")
            if args.verbose:
                import traceback
                console.print(traceback.format_exc())
    
    console.print()
    console.print("[bold cyan]" + "=" * 60)
    console.print("[bold cyan]  感谢使用!")
    console.print("[bold cyan]" + "=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n程序已退出")
        sys.exit(0)