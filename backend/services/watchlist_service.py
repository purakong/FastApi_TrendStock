"""
Watchlist management service
"""
import json
import os
import sys
from typing import Dict, List, Optional

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.models.watchlist_models import WatchlistResponse


class WatchlistService:
    """Watchlist management service"""
    
    def __init__(self):
        """Initialize watchlist service"""
        self.watchlist_file = os.path.join(project_root, "cache", "watchlists", "watchlists.json")
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Ensure watchlist file exists"""
        os.makedirs(os.path.dirname(self.watchlist_file), exist_ok=True)
        if not os.path.exists(self.watchlist_file):
            default_data = {
                "기본 관심종목": [],
                "Mystock List": []
            }
            self._save_watchlists(default_data)
    
    def _load_watchlists(self) -> Dict[str, List[str]]:
        """Load watchlists from JSON file"""
        try:
            with open(self.watchlist_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            raise Exception(f"Failed to load watchlists: {str(e)}")
    
    def _save_watchlists(self, watchlists: Dict[str, List[str]]):
        """Save watchlists to JSON file"""
        try:
            with open(self.watchlist_file, 'w', encoding='utf-8') as f:
                json.dump(watchlists, f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise Exception(f"Failed to save watchlists: {str(e)}")
    
    async def get_all_watchlists(self) -> List[WatchlistResponse]:
        """Get all watchlists"""
        watchlists = self._load_watchlists()
        return [
            WatchlistResponse(
                name=name,
                stocks=stocks,
                total=len(stocks)
            )
            for name, stocks in watchlists.items()
        ]
    
    async def get_watchlist(self, name: str) -> Optional[WatchlistResponse]:
        """Get a specific watchlist by name"""
        watchlists = self._load_watchlists()
        if name not in watchlists:
            return None
        
        stocks = watchlists[name]
        return WatchlistResponse(
            name=name,
            stocks=stocks,
            total=len(stocks)
        )
    
    async def create_watchlist(self, name: str, stocks: List[str]) -> WatchlistResponse:
        """Create a new watchlist"""
        if not name.strip():
            raise ValueError("Watchlist name cannot be empty")
        
        watchlists = self._load_watchlists()
        if name in watchlists:
            raise ValueError(f"Watchlist '{name}' already exists")
        
        watchlists[name] = stocks
        self._save_watchlists(watchlists)
        
        return WatchlistResponse(
            name=name,
            stocks=stocks,
            total=len(stocks)
        )
    
    async def update_watchlist(self, name: str, stocks: List[str]) -> Optional[WatchlistResponse]:
        """Update an existing watchlist"""
        watchlists = self._load_watchlists()
        if name not in watchlists:
            return None
        
        watchlists[name] = stocks
        self._save_watchlists(watchlists)
        
        return WatchlistResponse(
            name=name,
            stocks=stocks,
            total=len(stocks)
        )
    
    async def delete_watchlist(self, name: str) -> bool:
        """Delete a watchlist"""
        watchlists = self._load_watchlists()
        if name not in watchlists:
            return False
        
        del watchlists[name]
        self._save_watchlists(watchlists)
        return True
    
    async def add_stock_to_watchlist(self, name: str, stock: str) -> Optional[WatchlistResponse]:
        """Add a stock to watchlist"""
        watchlists = self._load_watchlists()
        if name not in watchlists:
            return None
        
        if stock not in watchlists[name]:
            watchlists[name].append(stock)
            self._save_watchlists(watchlists)
        
        return WatchlistResponse(
            name=name,
            stocks=watchlists[name],
            total=len(watchlists[name])
        )
    
    async def remove_stock_from_watchlist(self, name: str, stock: str) -> Optional[WatchlistResponse]:
        """Remove a stock from watchlist"""
        watchlists = self._load_watchlists()
        if name not in watchlists:
            return None
        
        if stock in watchlists[name]:
            watchlists[name].remove(stock)
            self._save_watchlists(watchlists)
        
        return WatchlistResponse(
            name=name,
            stocks=watchlists[name],
            total=len(watchlists[name])
        )
