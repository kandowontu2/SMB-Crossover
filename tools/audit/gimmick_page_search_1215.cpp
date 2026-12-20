// Score whole score-page permutations against the existing outer LZ format.
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <random>
#include <vector>
using namespace std;
using Bytes=vector<unsigned char>;
int cost(const unsigned char *s) {
    int head[16384]={}, prev[8192], dp[8193]={}, match[8192]={};
    for(int i=0;i<8190;i++){
        int h=(s[i]*961+s[i+1]*31+s[i+2])&16383;
        prev[i]=head[h]; head[h]=i+1;
        int lim=min(255,8192-i);
        for(int j=prev[i]-1;j>=max(0,i-4096);j=prev[j]-1){
            if(s[j+match[i]]!=s[i+match[i]])continue;
            int n=0;
            while(n<lim && s[i+n]==s[j+n])++n;
            match[i]=max(match[i],n);
            if(n==lim)break;
        }
    }
    int q[8193],l=0,r=0;
    for(int i=8191;i>=0;--i){
        while(l<r && q[l]>i+128)++l;
        while(l<r && dp[q[r-1]]+q[r-1]>=dp[i+1]+i+1)--r;
        q[r++]=i+1;
        int best=dp[q[l]]+q[l]-i+1;
        for(int j=3;j<=match[i];j++)best=min(best,dp[i+j]+2+(j>=10));
        dp[i]=best;
    }
    return dp[0];
}
int main(){
    Bytes base(16384);
    int x;
    for(auto &b:base){if(!(cin>>x))return 1;b=x;}
    vector<Bytes> pages(65);
    vector<int> order;
    for(int i=0;i<65;i++){
        int start,n;cin>>start>>n;
        pages[i]=Bytes(base.begin()+start,base.begin()+start+n);
        fill_n(base.begin()+start,n,0);
        cin>>x;order.push_back(x);
    }
    auto score=[&](){
        Bytes s=base;int p=2048;
        for(int i:order){
            int n=pages[i].size();
            if(p<8192 && p+n>8192)p=0x2f00;
            if(p==8192)p=0x2f00;
            if(p+n>0x3600)return 99999;
            s[0x3a47+i]=p&255;s[0x3a88+i]=0xa0+(p>>8);
            copy(pages[i].begin(),pages[i].end(),s.begin()+p);p+=n;
        }
        return cost(s.data())+cost(s.data()+8192);
    };
    mt19937 rng(1215);
    int best=score(),cur=best;
    cout<<best<<endl;
    auto winner=order;
    for(int t=0;t<24000;t++){
        auto old=order;
        int i=rng()%65,j=rng()%65;
        if(rng()%2)swap(order[i],order[j]);
        else {int k=order[i];order.erase(order.begin()+i);order.insert(order.begin()+j,k);}
        int v=score();
        double temp=2.5*(1.-(t%6000)/6000.)+.05;
        if(v<best){best=v;winner=order;}
        if(v<=cur || generate_canonical<double,32>(rng)<exp((cur-v)/temp))cur=v;
        else order=old;
        if(t%6000==5999){order=winner;cur=best;}
    }
    cout<<best;
    for(int i:winner)cout<<" "<<i;
    cout<<endl;
}
